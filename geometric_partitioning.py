from typing import List, Tuple, Dict, Set
from pytket.pauli import QubitPauliString


def get_term_support(pauli_string: QubitPauliString) -> Set[int]:
    return {qubit.index[0] for qubit in pauli_string.to_dict().keys()}


def create_brick_layers(n_qubits: int, k: int) -> List[List[Tuple[int, int]]]:
    layers = []

    for offset in range(k):
        layer = []
        start = offset

        while start < n_qubits:
            end = min(start + k, n_qubits)
            if end > start:
                layer.append((start, end))
            start += k

        if layer:
            layers.append(layer)

    return layers


def assign_terms_to_bricks(
    hamiltonian_terms: List[Tuple[QubitPauliString, float]],
    brick_layers: List[List[Tuple[int, int]]]
) -> Dict[Tuple[int, Tuple[int, int]], List[Tuple[QubitPauliString, float]]]:

    brick_terms = {}
    for layer_idx, layer in enumerate(brick_layers):
        for brick in layer:
            brick_terms[(layer_idx, brick)] = []

    for term, coeff in hamiltonian_terms:
        support = get_term_support(term)
        min_qubit = min(support)
        max_qubit = max(support)

        assigned = False
        for layer_idx, layer in enumerate(brick_layers):
            for brick in layer:
                brick_start, brick_end = brick
                if min_qubit >= brick_start and max_qubit < brick_end:
                    brick_terms[(layer_idx, brick)].append((term, coeff))
                    assigned = True
                    break
            if assigned:
                break

    return brick_terms
