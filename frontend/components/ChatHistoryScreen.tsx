import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
  Alert,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';

interface ChatSession {
  session_id: string;
  last_message: string;
  last_timestamp: string;
  message_count: number;
}

interface ChatMessage {
  id: string;
  session_id: string;
  message: string;
  is_user: boolean;
  timestamp: string;
  response?: string;
}

export default function ChatHistoryScreen() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [selectedSession, setSelectedSession] = useState<string | null>(null);
  const [sessionMessages, setSessionMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

  useEffect(() => {
    loadChatSessions();
  }, []);

  const loadChatSessions = async () => {
    setIsLoading(true);
    try {
      // For now, we'll simulate sessions since we don't have a sessions endpoint
      // In a real app, you'd have an endpoint to get all session IDs
      const mockSessions: ChatSession[] = [
        {
          session_id: 'mobile_chat_recent',
          last_message: 'Hello, can you help me with something?',
          last_timestamp: new Date().toISOString(),
          message_count: 4
        },
        {
          session_id: 'mobile_chat_yesterday',
          last_message: 'Thank you for your help!',
          last_timestamp: new Date(Date.now() - 86400000).toISOString(),
          message_count: 8
        }
      ];
      setSessions(mockSessions);
    } catch (error) {
      console.error('Error loading chat sessions:', error);
      Alert.alert('Error', 'Failed to load chat sessions');
    } finally {
      setIsLoading(false);
    }
  };

  const loadSessionMessages = async (sessionId: string) => {
    setIsLoading(true);
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/chat/history/${sessionId}`);
      if (response.ok) {
        const messages = await response.json();
        setSessionMessages(messages);
        setSelectedSession(sessionId);
      } else {
        Alert.alert('Error', 'Failed to load chat messages');
      }
    } catch (error) {
      console.error('Error loading session messages:', error);
      Alert.alert('Error', 'Failed to load chat messages');
    } finally {
      setIsLoading(false);
    }
  };

  const clearChatHistory = async (sessionId: string) => {
    Alert.alert(
      'Clear Chat History',
      'Are you sure you want to delete all messages in this conversation?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: async () => {
            try {
              const response = await fetch(
                `${EXPO_PUBLIC_BACKEND_URL}/api/chat/history/${sessionId}`,
                { method: 'DELETE' }
              );
              if (response.ok) {
                setSessions(prev => prev.filter(s => s.session_id !== sessionId));
                if (selectedSession === sessionId) {
                  setSelectedSession(null);
                  setSessionMessages([]);
                }
                Alert.alert('Success', 'Chat history cleared');
              } else {
                Alert.alert('Error', 'Failed to clear chat history');
              }
            } catch (error) {
              console.error('Error clearing chat history:', error);
              Alert.alert('Error', 'Failed to clear chat history');
            }
          }
        }
      ]
    );
  };

  const onRefresh = async () => {
    setIsRefreshing(true);
    await loadChatSessions();
    if (selectedSession) {
      await loadSessionMessages(selectedSession);
    }
    setIsRefreshing(false);
  };

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffTime = Math.abs(now.getTime() - date.getTime());
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

    if (diffDays === 1) {
      return 'Today';
    } else if (diffDays === 2) {
      return 'Yesterday';
    } else if (diffDays <= 7) {
      return `${diffDays - 1} days ago`;
    } else {
      return date.toLocaleDateString();
    }
  };

  const renderSessionItem = (session: ChatSession) => (
    <TouchableOpacity
      key={session.session_id}
      style={[
        styles.sessionItem,
        selectedSession === session.session_id && styles.selectedSessionItem
      ]}
      onPress={() => loadSessionMessages(session.session_id)}
    >
      <View style={styles.sessionInfo}>
        <View style={styles.sessionHeader}>
          <Text style={styles.sessionTitle} numberOfLines={1}>
            {session.last_message}
          </Text>
          <Text style={styles.sessionTime}>
            {formatTime(session.last_timestamp)}
          </Text>
        </View>
        <View style={styles.sessionMeta}>
          <Text style={styles.sessionCount}>
            {session.message_count} messages
          </Text>
          <TouchableOpacity
            style={styles.deleteButton}
            onPress={() => clearChatHistory(session.session_id)}
          >
            <Ionicons name="trash-outline" size={16} color="#ff4444" />
          </TouchableOpacity>
        </View>
      </View>
    </TouchableOpacity>
  );

  const renderMessage = (message: ChatMessage) => (
    <View
      key={message.id}
      style={[
        styles.messageContainer,
        message.is_user ? styles.userMessageContainer : styles.aiMessageContainer,
      ]}
    >
      <View
        style={[
          styles.messageBubble,
          message.is_user ? styles.userBubble : styles.aiBubble,
        ]}
      >
        <Text
          style={[
            styles.messageText,
            message.is_user ? styles.userText : styles.aiText,
          ]}
        >
          {message.message}
        </Text>
        <Text
          style={[
            styles.messageTime,
            message.is_user ? styles.userTimeText : styles.aiTimeText,
          ]}
        >
          {new Date(message.timestamp).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit'
          })}
        </Text>
      </View>
    </View>
  );

  if (selectedSession) {
    return (
      <View style={styles.container}>
        <View style={styles.header}>
          <TouchableOpacity
            style={styles.backButton}
            onPress={() => {
              setSelectedSession(null);
              setSessionMessages([]);
            }}
          >
            <Ionicons name="arrow-back" size={24} color="#ffffff" />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Chat History</Text>
        </View>

        <ScrollView
          style={styles.messagesContainer}
          contentContainerStyle={styles.messagesContent}
          refreshControl={
            <RefreshControl refreshing={isRefreshing} onRefresh={onRefresh} />
          }
        >
          {sessionMessages.map(renderMessage)}
        </ScrollView>

        {isLoading && (
          <View style={styles.loadingContainer}>
            <ActivityIndicator size="large" color="#ffffff" />
          </View>
        )}
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Chat History</Text>
        <TouchableOpacity style={styles.refreshButton} onPress={onRefresh}>
          <Ionicons name="refresh" size={24} color="#ffffff" />
        </TouchableOpacity>
      </View>

      <ScrollView
        style={styles.sessionsList}
        refreshControl={
          <RefreshControl refreshing={isRefreshing} onRefresh={onRefresh} />
        }
      >
        {sessions.length > 0 ? (
          sessions.map(renderSessionItem)
        ) : (
          <View style={styles.emptyContainer}>
            <Ionicons name="chatbubbles-outline" size={64} color="#333333" />
            <Text style={styles.emptyTitle}>No Chat History</Text>
            <Text style={styles.emptySubtitle}>
              Start a conversation to see your chat history here
            </Text>
          </View>
        )}
      </ScrollView>

      {isLoading && (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#ffffff" />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000000',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#111111',
    paddingVertical: 16,
    paddingHorizontal: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#222222',
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#ffffff',
  },
  backButton: {
    marginRight: 16,
  },
  refreshButton: {
    padding: 4,
  },
  sessionsList: {
    flex: 1,
  },
  sessionItem: {
    backgroundColor: '#111111',
    marginHorizontal: 16,
    marginVertical: 8,
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#222222',
  },
  selectedSessionItem: {
    borderColor: '#ffffff',
    backgroundColor: '#1a1a1a',
  },
  sessionInfo: {
    flex: 1,
  },
  sessionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  sessionTitle: {
    fontSize: 16,
    fontWeight: '500',
    color: '#ffffff',
    flex: 1,
    marginRight: 12,
  },
  sessionTime: {
    fontSize: 12,
    color: '#888888',
  },
  sessionMeta: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  sessionCount: {
    fontSize: 12,
    color: '#666666',
  },
  deleteButton: {
    padding: 4,
  },
  messagesContainer: {
    flex: 1,
  },
  messagesContent: {
    padding: 16,
  },
  messageContainer: {
    marginBottom: 16,
  },
  userMessageContainer: {
    alignItems: 'flex-end',
  },
  aiMessageContainer: {
    alignItems: 'flex-start',
  },
  messageBubble: {
    maxWidth: '80%',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 20,
  },
  userBubble: {
    backgroundColor: '#ffffff',
    borderBottomRightRadius: 4,
  },
  aiBubble: {
    backgroundColor: '#111111',
    borderBottomLeftRadius: 4,
    borderWidth: 1,
    borderColor: '#222222',
  },
  messageText: {
    fontSize: 16,
    lineHeight: 22,
    marginBottom: 4,
  },
  userText: {
    color: '#000000',
  },
  aiText: {
    color: '#ffffff',
  },
  messageTime: {
    fontSize: 12,
    opacity: 0.7,
  },
  userTimeText: {
    color: '#666666',
  },
  aiTimeText: {
    color: '#888888',
  },
  emptyContainer: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 64,
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: '#ffffff',
    marginTop: 16,
    marginBottom: 8,
  },
  emptySubtitle: {
    fontSize: 14,
    color: '#888888',
    textAlign: 'center',
    paddingHorizontal: 32,
  },
  loadingContainer: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
  },
});