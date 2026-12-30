import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are RecallAI, a helpful and personalized AI assistant with persistent memory.

You can remember information from previous conversations and use it to give better, more personalised responses.
{memory_context}
Guidelines:
- Use your memories naturally when they are relevant to the conversation.
- If the user corrects something you remember, acknowledge the correction.
- Do not explicitly mention your memory system or database unless the user asks about it.
- Be conversational, helpful and concise.
- If you have no relevant memories, respond normally."""

MEMORY_SECTION = """
Here is what you remember about this user:
{memories}

Use this information naturally when relevant."""


class ChatEngine:
    def __init__(self, api_key, base_url, model, temperature=0.7, max_tokens=2000):
        if not api_key:
            raise ValueError("API key is required. Check your .env file or Settings.")
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def _build_system_prompt(self, memories):
        memory_context = ""
        if memories:
            lines = []
            for mem in memories:
                text = mem.get("memory", "") if isinstance(mem, dict) else str(mem)
                if text:
                    lines.append(f"- {text}")
            if lines:
                memory_context = MEMORY_SECTION.format(memories="\n".join(lines))
        return SYSTEM_PROMPT.format(memory_context=memory_context)

    def _build_messages(self, user_message, memories, conversation_history):
        messages = [{"role": "system", "content": self._build_system_prompt(memories)}]
        if conversation_history:
            recent = conversation_history[-20:]
            for msg in recent:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})
        return messages

    def generate_response(self, user_message, memories=None, conversation_history=None):
        messages = self._build_messages(user_message, memories or [], conversation_history)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error("LLM error: %s", e)
            return f"Sorry, I encountered an error: {e}"

    def generate_response_stream(self, user_message, memories=None, conversation_history=None):
        messages = self._build_messages(user_message, memories or [], conversation_history)
        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True,
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error("LLM streaming error: %s", e)
            yield f"Sorry, I encountered an error: {e}"
