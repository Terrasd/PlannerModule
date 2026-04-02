from .algorithm_registry import AlgorithmRegistry
from .johnson import (
    algorithm_johnson_1,
    algorithm_johnson_2,
    algorithm_johnson_3,
    algorithm_johnson_4,
    algorithm_johnson_5,
)
from .petrov import algorithm_petrov_1, algorithm_petrov_2, algorithm_petrov_3

ALGORITHMS = AlgorithmRegistry()

_ALGORITHM_MAP = {
    "johnson_1": algorithm_johnson_1,
    "johnson_2": algorithm_johnson_2,
    "johnson_3": algorithm_johnson_3,
    "johnson_4": algorithm_johnson_4,
    "johnson_5": algorithm_johnson_5,
    "petrov_1": algorithm_petrov_1,
    "petrov_2": algorithm_petrov_2,
    "petrov_3": algorithm_petrov_3,
}

for algorithm_key, algorithm_handler in _ALGORITHM_MAP.items():
    ALGORITHMS.register(algorithm_key, algorithm_handler)
