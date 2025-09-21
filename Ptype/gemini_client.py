import google.generativeai as genai
from typing import Dict
from config import Config

class GeminiClient:
	def __init__(self):
		if not Config.GEMINI_API_KEY:
			raise RuntimeError('GEMINI_API_KEY not configured')
		genai.configure(api_key=Config.GEMINI_API_KEY)
		self.model_name = Config.GEMINI_MODEL
		self.max_output_tokens = 1024

	def generate(self, system: str, user: str) -> str:
		model = genai.GenerativeModel(self.model_name, system_instruction=system)
		resp = model.generate_content(user)
		return (resp.text or '').strip()

	def chat(self, messages: list) -> str:
		# messages: list of {role, content}
		sys = ''
		user = ''
		for m in messages:
			if m.get('role') == 'system':
				sys = m.get('content') or sys
			elif m.get('role') == 'user':
				user += (m.get('content') or '') + "\n"
		return self.generate(sys, user)
