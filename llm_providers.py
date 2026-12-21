"""Lớp nhà cung cấp LLM miễn phí cho agent làm video ngắn.

- Chỉ dùng thư viện chuẩn của Python (không cần pip install).
- Nhiều nhà cung cấp, mỗi nhà có thể có nhiều key (cách nhau bằng dấu phẩy).
- Hết hạn mức (429) hoặc lỗi máy chủ (5xx) thì tự tạm nghỉ key đó và chuyển sang key/nhà khác.

Dùng:
    from llm_providers import LLM
    llm = LLM()
    print(llm.ask("Viết hook 3 giây cho áo phông nam 99K"))
    data = llm.ask_json("Trả JSON {hook, loi_thoai} cho video áo phông nam")
"""
import json
import os
import re
import time
import urllib.error
import urllib.request

# Tên model thay đổi theo thời gian: nếu báo lỗi 404/model not found,
# đặt lại biến môi trường tương ứng (xem .env.example).
PROVIDERS = [
    {
        "name": "groq",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "keys_env": "GROQ_API_KEYS",
        "model_env": "GROQ_MODEL",
        "default_model": "llama-3.3-70b-versatile",
    },
    {
        "name": "gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "keys_env": "GEMINI_API_KEYS",
        "model_env": "GEMINI_MODEL",
        "default_model": "gemini-2.5-flash",
    },
    {
        "name": "cerebras",
        "url": "https://api.cerebras.ai/v1/chat/completions",
        "keys_env": "CEREBRAS_API_KEYS",
        "model_env": "CEREBRAS_MODEL",
        "default_model": "llama-3.3-70b",
    },
    {
        "name": "openrouter",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "keys_env": "OPENROUTER_API_KEYS",
        "model_env": "OPENROUTER_MODEL",
        "default_model": "meta-llama/llama-3.3-70b-instruct:free",
    },
]

COOLDOWN_429 = 60   # giây nghỉ khi hết hạn mức
COOLDOWN_ERR = 20   # giây nghỉ khi lỗi khác


class LLMError(Exception):
    pass


class LLM:
    def __init__(self, providers=None, timeout=60):
        self.timeout = timeout
        self.slots = []  # mỗi slot = một cặp (nhà cung cấp, key)
        for p in providers or PROVIDERS:
            keys = [k.strip() for k in os.environ.get(p["keys_env"], "").split(",") if k.strip()]
            model = os.environ.get(p["model_env"], p["default_model"])
            for k in keys:
                self.slots.append({"name": p["name"], "url": p["url"], "model": model,
                                   "key": k, "until": 0.0})
        if not self.slots:
            raise LLMError("Chưa có key nào. Điền ít nhất một *_API_KEYS (xem .env.example).")
        self._next = 0

    def _call(self, slot, messages, temperature, json_mode):
        body = {"model": slot["model"], "messages": messages, "temperature": temperature}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        req = urllib.request.Request(
            slot["url"],
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + slot["key"]},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            data = json.load(r)
        return data["choices"][0]["message"]["content"]

    def chat(self, messages, temperature=0.7, json_mode=False):
        """Thử lần lượt các slot còn khả dụng; trả về nội dung trả lời."""
        n = len(self.slots)
        errors = []
        for i in range(n):
            slot = self.slots[(self._next + i) % n]
            if slot["until"] > time.time():
                continue
            try:
                out = self._call(slot, messages, temperature, json_mode)
                self._next = (self._next + i + 1) % n  # xoay vòng để chia đều hạn mức
                return out
            except urllib.error.HTTPError as e:
                slot["until"] = time.time() + (COOLDOWN_429 if e.code == 429 else COOLDOWN_ERR)
                errors.append(f"{slot['name']}: HTTP {e.code}")
            except Exception as e:  # mạng, timeout, JSON hỏng...
                slot["until"] = time.time() + COOLDOWN_ERR
                errors.append(f"{slot['name']}: {type(e).__name__}")
        raise LLMError("Tất cả nhà cung cấp đều lỗi hoặc đang nghỉ: " + "; ".join(errors or ["hết slot"]))

    def ask(self, prompt, system=None, **kw):
        msgs = ([{"role": "system", "content": system}] if system else []) + \
               [{"role": "user", "content": prompt}]
        return self.chat(msgs, **kw)

    def ask_json(self, prompt, system=None, **kw):
        """Trả về dict/list đã parse. Bóc cả trường hợp model bọc ```json ... ```."""
        text = self.ask(prompt, system=system, json_mode=True, **kw)
        m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
        return json.loads(m.group(1) if m else text)
