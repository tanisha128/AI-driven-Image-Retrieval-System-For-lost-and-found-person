"""
Chatbot Router - AI-powered assistant using NVIDIA API
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os
from typing import List, Optional

router = APIRouter(prefix="/api/chatbot", tags=["Chatbot"])

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[Message]] = []


class ChatResponse(BaseModel):
    response: str
    success: bool
    error: Optional[str] = None


@router.post("/chat", response_model=ChatResponse)
async def chat_with_ai(request: ChatRequest):
    """
    Send a message to the AI chatbot and get a response
    """
    if not NVIDIA_API_KEY:
        raise HTTPException(
            status_code=500, 
            detail="NVIDIA API key not configured"
        )

    try:
        # Build conversation context
        messages = []
        
        # Add system context about the Hope in Pixels system
        system_context = """You are an AI assistant for Hope in Pixels, a facial recognition system 
        for missing person identification. You help users with:
        - Navigating the system
        - Understanding match confidence scores
        - Reporting missing or found persons
        - Interpreting dashboard statistics
        - General questions about the platform
        
        Be helpful, concise, and professional. If asked about technical details, explain them clearly."""
        
        messages.append({"role": "system", "content": system_context})
        
        # Add conversation history
        for msg in request.conversation_history[-5:]:  # Last 5 messages for context
            messages.append({"role": msg.role, "content": msg.content})
        
        # Add current user message
        messages.append({"role": "user", "content": request.message})

        # Call NVIDIA API
        headers = {
            "Authorization": f"Bearer {NVIDIA_API_KEY}",
            "Accept": "application/json"
        }

        payload = {
            "model": "google/gemma-3n-e2b-it",
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.20,
            "top_p": 0.70,
            "frequency_penalty": 0.00,
            "presence_penalty": 0.00,
            "stream": False
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(NVIDIA_API_URL, headers=headers, json=payload)
            
            # Log the full response for debugging
            print(f"NVIDIA API Status: {response.status_code}")
            print(f"NVIDIA API Response: {response.text}")
            
            response.raise_for_status()
            
            data = response.json()
            ai_response = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            if not ai_response:
                ai_response = "I apologize, but I couldn't generate a response. Please try again."

            return ChatResponse(
                response=ai_response,
                success=True
            )

    except httpx.HTTPError as e:
        print(f"NVIDIA API Error: {str(e)}")
        return ChatResponse(
            response="I'm having trouble connecting right now. Please try again in a moment.",
            success=False,
            error=str(e)
        )
    except Exception as e:
        return ChatResponse(
            response="An unexpected error occurred. Please try again.",
            success=False,
            error=str(e)
        )


@router.get("/status")
async def chatbot_status():
    """
    Check if the chatbot is properly configured
    """
    return {
        "configured": bool(NVIDIA_API_KEY),
        "model": "google/gemma-3n-e2b-it",
        "status": "ready" if NVIDIA_API_KEY else "not_configured"
    }
