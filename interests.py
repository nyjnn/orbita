import math
from functools import lru_cache
from pathlib import Path

MODEL = Path(__file__).with_name("model")


@lru_cache(maxsize=1)
def load_model():
    # Локальная ONNX-версия Vuy/rubert-tiny2-onnx. Загружаем один раз.
    from tokenizers import Tokenizer
    from onnxruntime import InferenceSession
    from huggingface_hub import hf_hub_download
    from hashlib import sha256

    # Файлы сети хранятся в кеше хостинга. Ответы пользователя туда не передаются.
    def model_file(name, expected):
        path = Path(hf_hub_download("Vuy/rubert-tiny2-onnx", filename=name))
        check = sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                check.update(chunk)
        if check.hexdigest() != expected:
            raise ValueError("Версия модели отличается от проверенной")
        return str(path)

    tokenizer = Tokenizer.from_file(model_file("tokenizer.json", "139995a730139fb2158226e69c5879159c020a71c33c87d65124914663f618ad"))
    tokenizer.enable_truncation(max_length=512)
    session = InferenceSession(model_file("model_optimized.onnx", "39dcd6f039c9dfa269795259cec99ca85c75a2002ba72efe186b8068a8d7ad03"),
                               providers=["CPUExecutionProvider"])
    return tokenizer, session


@lru_cache(maxsize=512)
def program_vector(text):
    return embed(text)


def embed(text):
    import numpy as np
    tokenizer, session = load_model()
    tokens = tokenizer.encode(text)
    inputs = {"input_ids": np.array([tokens.ids], dtype=np.int64),
              "attention_mask": np.array([tokens.attention_mask], dtype=np.int64),
              "token_type_ids": np.array([tokens.type_ids], dtype=np.int64)}
    # В ruBERT-tiny2 первый токен CLS представляет смысл всего текста.
    output = session.run(["last_hidden_state"], inputs)[0]
    return output[0, 0].tolist()


def similarity(a, b):
    # Косинус угла между векторами переводим из [-1, 1] в [0, 100].
    if not a or len(a) != len(b):
        raise ValueError
    length = math.hypot(*a) * math.hypot(*b)
    if not length or not math.isfinite(length):
        raise ValueError
    cosine = sum(x * y for x, y in zip(a, b)) / length
    return max(0, min(100, (cosine + 1) * 50))


def analyze(text, descriptions):
    if not text.strip():
        return {}
    interests = embed(text.strip())
    results = {}
    for index, description in descriptions.dropna().items():
        if description.strip():
            results[index] = similarity(interests, program_vector(description.strip()))
    return results
