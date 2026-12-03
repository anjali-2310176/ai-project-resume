"""Turns text into vectors, locally.

Model choice: minishlab/potion-base-32M, a *static* embedding model. Static
means each token has a fixed vector that is looked up and averaged, with no
transformer forward pass. That matters twice here:

1. Storage. A transformer model pulls in PyTorch, roughly 1-2 GB installed.
   This model is about 128 MB and needs only NumPy. On a machine that is 91%
   full, that is the difference between the project running and not.
2. Speed. The cache only pays off if a lookup is far cheaper than the API call
   it replaces. Static embedding takes ~1ms per prompt; a transformer takes
   15-30ms on CPU. Against an 800ms API call both look fast, but the cheaper
   one leaves more headroom.

The tradeoff is quality, and it was measured rather than assumed. See
docs/architecture.md decision D8.
"""

import numpy as np
from model2vec import StaticModel

MODEL_NAME = "minishlab/potion-base-32M"


class Embedder:
    def __init__(self, model_name: str = MODEL_NAME) -> None:
        self.model_name = model_name
        self._model = StaticModel.from_pretrained(model_name)
        self.dim = int(self._model.dim)

    def encode(self, texts: list[str]) -> np.ndarray:
        """Return unit-length vectors, one row per text.

        Vectors are normalised to length 1 so that cosine similarity becomes a
        plain dot product. That lets the whole search be one matrix multiply.
        """
        vectors = np.asarray(self._model.encode(texts), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        # Guard against divide-by-zero on empty strings.
        norms[norms == 0] = 1.0
        return vectors / norms

    def encode_one(self, text: str) -> np.ndarray:
        return self.encode([text])[0]
