from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import httpx

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="AI Chat Assistant API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    message: str
    is_user: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    response: Optional[str] = None

class ChatMessageCreate(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    id: str
    message: str
    response: str
    timestamp: datetime

class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StatusCheckCreate(BaseModel):
    client_name: str

# N8N Configuration
N8N_WEBHOOK_URL = "https://n8n-latest-e2fy.onrender.com/webhook-test/debe5eb2-84e0-4197-ac4b-2bde89764f23"

# Chat endpoints
@api_router.post("/chat/send", response_model=ChatResponse)
async def send_chat_message(input: ChatMessageCreate):
    try:
        # Save user message to database
        user_message = ChatMessage(
            session_id=input.session_id,
            message=input.message,
            is_user=True
        )
        await db.chat_messages.insert_one(user_message.dict())
        
        # Send message to n8n webhook
        ai_response = "I received your message, but I'm not sure how to respond right now."
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                n8n_payload = {
                    "message": input.message,
                    "session_id": input.session_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                response = await client.post(N8N_WEBHOOK_URL, json=n8n_payload)
                
                if response.status_code == 200:
                    # Parse n8n response
                    n8n_data = response.json()
                    ai_response = n8n_data.get('response', n8n_data.get('message', ai_response))
                elif response.status_code == 404:
                    # N8N webhook not registered/active
                    ai_response = f"Hello! I see you sent: '{input.message}'. My AI brain (n8n workflow) is currently sleeping 😴. Please activate your n8n workflow first by clicking 'Execute workflow' in your n8n canvas, then try again!"
                else:
                    ai_response = f"I received your message '{input.message}' but encountered a technical issue (HTTP {response.status_code}). Please try again or check your n8n workflow."
                    
        except httpx.TimeoutException:
            ai_response = f"I see you sent: '{input.message}'. I'm thinking really hard about this, but my response is taking too long. My n8n workflow might be busy - please try again!"
        except Exception as e:
            logging.error(f"N8N webhook error: {str(e)}")
            ai_response = f"Thanks for your message: '{input.message}'. I'm having some technical difficulties connecting to my AI brain right now. Please check your n8n workflow setup and try again!"
            
            # Save AI response to database
            ai_message = ChatMessage(
                session_id=input.session_id,
                message=ai_response,
                is_user=False,
                response=ai_response
            )
            await db.chat_messages.insert_one(ai_message.dict())
            
            return ChatResponse(
                id=user_message.id,
                message=input.message,
                response=ai_response,
                timestamp=user_message.timestamp
            )
            
    except httpx.TimeoutException:
        raise HTTPException(status_code=408, detail="Request to AI service timed out")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"AI service error: {e.response.status_code}")
    except Exception as e:
        logging.error(f"Error in send_chat_message: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@api_router.get("/chat/history/{session_id}", response_model=List[ChatMessage])
async def get_chat_history(session_id: str, limit: int = 50):
    try:
        messages = await db.chat_messages.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).limit(limit).to_list(limit)
        
        return [ChatMessage(**message) for message in messages]
    except Exception as e:
        logging.error(f"Error in get_chat_history: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@api_router.delete("/chat/history/{session_id}")
async def clear_chat_history(session_id: str):
    try:
        result = await db.chat_messages.delete_many({"session_id": session_id})
        return {"deleted_count": result.deleted_count}
    except Exception as e:
        logging.error(f"Error in clear_chat_history: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Existing routes
@api_router.get("/")
async def root():
    return {"message": "AI Chat Assistant API is running"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()