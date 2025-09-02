#!/usr/bin/env python3
"""
Comprehensive Backend API Tests for AI Chat Assistant
Tests the FastAPI backend with n8n integration and MongoDB storage
"""

import asyncio
import httpx
import json
import os
from datetime import datetime
from typing import Dict, Any

# Get backend URL from environment
BACKEND_URL = "https://elegant-chatbot.preview.emergentagent.com/api"
N8N_WEBHOOK_URL = "https://n8n-latest-e2fy.onrender.com/webhook-test/debe5eb2-84e0-4197-ac4b-2bde89764f23"

class BackendTester:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.test_session_id = "test_session_123"
        self.results = []
        
    async def log_result(self, test_name: str, success: bool, details: str, response_data: Any = None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {details}")
        if response_data and not success:
            print(f"   Response: {response_data}")
    
    async def test_health_check(self):
        """Test 1: Basic API health check at /api/"""
        try:
            response = await self.client.get(f"{BACKEND_URL}/")
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    await self.log_result(
                        "API Health Check", 
                        True, 
                        f"API is running - Status: {response.status_code}", 
                        data
                    )
                else:
                    await self.log_result(
                        "API Health Check", 
                        False, 
                        "API responded but missing expected message field", 
                        data
                    )
            else:
                await self.log_result(
                    "API Health Check", 
                    False, 
                    f"Unexpected status code: {response.status_code}", 
                    response.text
                )
        except Exception as e:
            await self.log_result(
                "API Health Check", 
                False, 
                f"Connection failed: {str(e)}"
            )
    
    async def test_n8n_webhook_direct(self):
        """Test 2: Direct n8n webhook connection"""
        try:
            test_payload = {
                "message": "Hello, can you help me test this chat system?",
                "session_id": self.test_session_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            response = await self.client.post(N8N_WEBHOOK_URL, json=test_payload)
            if response.status_code == 200:
                data = response.json()
                await self.log_result(
                    "N8N Webhook Direct Test", 
                    True, 
                    f"N8N webhook responded successfully - Status: {response.status_code}", 
                    data
                )
            else:
                await self.log_result(
                    "N8N Webhook Direct Test", 
                    False, 
                    f"N8N webhook failed - Status: {response.status_code}", 
                    response.text
                )
        except Exception as e:
            await self.log_result(
                "N8N Webhook Direct Test", 
                False, 
                f"N8N webhook connection failed: {str(e)}"
            )
    
    async def test_send_chat_message(self):
        """Test 3: Send chat message via POST /api/chat/send"""
        try:
            payload = {
                "session_id": self.test_session_id,
                "message": "Hello, can you help me test this chat system?"
            }
            
            response = await self.client.post(f"{BACKEND_URL}/chat/send", json=payload)
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "message", "response", "timestamp"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if not missing_fields:
                    await self.log_result(
                        "Send Chat Message", 
                        True, 
                        f"Chat message sent successfully - Got AI response: '{data.get('response', '')[:50]}...'", 
                        data
                    )
                else:
                    await self.log_result(
                        "Send Chat Message", 
                        False, 
                        f"Response missing required fields: {missing_fields}", 
                        data
                    )
            else:
                await self.log_result(
                    "Send Chat Message", 
                    False, 
                    f"Failed to send chat message - Status: {response.status_code}", 
                    response.text
                )
        except Exception as e:
            await self.log_result(
                "Send Chat Message", 
                False, 
                f"Error sending chat message: {str(e)}"
            )
    
    async def test_get_chat_history(self):
        """Test 4: Retrieve chat history via GET /api/chat/history/{session_id}"""
        try:
            response = await self.client.get(f"{BACKEND_URL}/chat/history/{self.test_session_id}")
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    if len(data) > 0:
                        # Check if we have both user and AI messages
                        user_messages = [msg for msg in data if msg.get('is_user', False)]
                        ai_messages = [msg for msg in data if not msg.get('is_user', True)]
                        
                        await self.log_result(
                            "Get Chat History", 
                            True, 
                            f"Retrieved {len(data)} messages ({len(user_messages)} user, {len(ai_messages)} AI)", 
                            {"message_count": len(data), "sample": data[0] if data else None}
                        )
                    else:
                        await self.log_result(
                            "Get Chat History", 
                            True, 
                            "Chat history endpoint works but no messages found (expected if this is first run)", 
                            data
                        )
                else:
                    await self.log_result(
                        "Get Chat History", 
                        False, 
                        "Chat history response is not a list", 
                        data
                    )
            else:
                await self.log_result(
                    "Get Chat History", 
                    False, 
                    f"Failed to get chat history - Status: {response.status_code}", 
                    response.text
                )
        except Exception as e:
            await self.log_result(
                "Get Chat History", 
                False, 
                f"Error getting chat history: {str(e)}"
            )
    
    async def test_mongodb_persistence(self):
        """Test 5: Verify MongoDB persistence by sending message and checking history"""
        try:
            # Clear any existing history first
            try:
                await self.client.delete(f"{BACKEND_URL}/chat/history/{self.test_session_id}")
            except:
                pass  # Ignore if delete fails
            
            # Send a unique test message
            test_message = f"MongoDB persistence test - {datetime.now().isoformat()}"
            payload = {
                "session_id": self.test_session_id,
                "message": test_message
            }
            
            # Send message
            send_response = await self.client.post(f"{BACKEND_URL}/chat/send", json=payload)
            if send_response.status_code != 200:
                await self.log_result(
                    "MongoDB Persistence Test", 
                    False, 
                    f"Failed to send test message for persistence check - Status: {send_response.status_code}"
                )
                return
            
            # Wait a moment for processing
            await asyncio.sleep(1)
            
            # Retrieve history
            history_response = await self.client.get(f"{BACKEND_URL}/chat/history/{self.test_session_id}")
            if history_response.status_code == 200:
                history_data = history_response.json()
                
                # Check if our test message is in the history
                found_message = False
                for msg in history_data:
                    if msg.get('message') == test_message and msg.get('is_user', False):
                        found_message = True
                        break
                
                if found_message:
                    await self.log_result(
                        "MongoDB Persistence Test", 
                        True, 
                        f"Message successfully stored and retrieved from MongoDB - {len(history_data)} total messages", 
                        {"test_message_found": True, "total_messages": len(history_data)}
                    )
                else:
                    await self.log_result(
                        "MongoDB Persistence Test", 
                        False, 
                        "Test message not found in chat history - MongoDB storage may have issues", 
                        {"history_count": len(history_data), "test_message": test_message}
                    )
            else:
                await self.log_result(
                    "MongoDB Persistence Test", 
                    False, 
                    f"Failed to retrieve history for persistence check - Status: {history_response.status_code}"
                )
                
        except Exception as e:
            await self.log_result(
                "MongoDB Persistence Test", 
                False, 
                f"Error in MongoDB persistence test: {str(e)}"
            )
    
    async def run_all_tests(self):
        """Run all backend tests"""
        print(f"🚀 Starting Backend API Tests for AI Chat Assistant")
        print(f"📍 Backend URL: {BACKEND_URL}")
        print(f"🔗 N8N Webhook: {N8N_WEBHOOK_URL}")
        print(f"🧪 Test Session ID: {self.test_session_id}")
        print("=" * 80)
        
        # Run tests in sequence
        await self.test_health_check()
        await self.test_n8n_webhook_direct()
        await self.test_send_chat_message()
        await self.test_get_chat_history()
        await self.test_mongodb_persistence()
        
        # Summary
        print("\n" + "=" * 80)
        print("📊 TEST SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for r in self.results if r['success'])
        total = len(self.results)
        
        print(f"✅ Passed: {passed}/{total}")
        print(f"❌ Failed: {total - passed}/{total}")
        
        if passed == total:
            print("🎉 All tests passed! Backend API is working correctly.")
        else:
            print("⚠️  Some tests failed. Check the details above.")
            
        return self.results
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

async def main():
    """Main test runner"""
    tester = BackendTester()
    try:
        results = await tester.run_all_tests()
        return results
    finally:
        await tester.close()

if __name__ == "__main__":
    asyncio.run(main())