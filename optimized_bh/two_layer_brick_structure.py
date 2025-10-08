import numpy as np
from typing import List, Tuple
from pytket.pauli import QubitPauliString


def create_two_layer_bricks(n_qubits: int, d: int) -> List[List[Tuple[int, int]]]:
    n_sites = n_qubits // d

    if n_qubits % d != 0:
        raise ValueError(f"n_qubits ({n_qubits}) must be divisible by d ({d})")

    layers = []

    even_layer = []
    for site_idx in range(0, n_sites - 1, 2):
        brick_start = site_idx * d
        brick_end = (site_idx + 2) * d
        if brick_end <= n_qubits:
            even_layer.append((brick_start, brick_end))

    if even_layer:
        layers.append(even_layer)

    odd_layer = []
    for site_idx in range(1, n_sites - 1, 2):
        brick_start = site_idx * d
        brick_end = (site_idx + 2) * d
        if brick_end <= n_qubits:
            odd_layer.append((brick_start, brick_end))

    if odd_layer:
        layers.append(odd_layer)

    return layers


def assign_terms_to_two_layer_bricks(hamiltonian_terms: List[Tuple[QubitPauliString, float]],
                                     brick_layers: List[List[Tuple[int, int]]]):
    brick_terms = {}

    for layer_idx, layer in enumerate(brick_layers):
        for brick in layer:
            brick_terms[(layer_idx, brick)] = []

    for term, coeff in hamiltonian_terms:
        pauli_dict = term.to_dict()
        if not pauli_dict:
            continue

        qubits = sorted([q.index[0] for q in pauli_dict.keys()])
        term_start = min(qubits)
        term_end = max(qubits) + 1

        assigned = False

        for layer_idx, layer in enumerate(brick_layers):
            if assigned:
                break

            for brick in layer:
                brick_start, brick_end = brick

                if term_start >= brick_start and term_end <= brick_end:
                    brick_key = (layer_idx, brick)
                    brick_terms[brick_key].append((term, coeff))
                    assigned = True
                    break

        if not assigned:
            raise ValueError(f"Term with qubits {qubits} could not be assigned to any brick!")

    return brick_terms


def verify_two_layer_structure(hamiltonian_terms, n_qubits, d):
    print("="*80)
    print("VERIFYING TWO-LAYER BRICK STRUCTURE")
    print("="*80)

    brick_layers = create_two_layer_bricks(n_qubits, d)

    print(f"\nSystem: {n_qubits} qubits, d={d}, {n_qubits//d} sites")
    print(f"Number of layers: {len(brick_layers)}")

    for layer_idx, layer in enumerate(brick_layers):
        print(f"\nLayer {layer_idx}: {len(layer)} bricks")
        for brick in layer:
            print(f"  Brick {brick}: qubits [{brick[0]}, {brick[1]}), sites [{brick[0]//d}, {brick[1]//d})")

    brick_terms = assign_terms_to_two_layer_bricks(hamiltonian_terms, brick_layers)

    total_terms_assigned = 0
    print(f"\nTerms per brick:")
    for layer_idx, layer in enumerate(brick_layers):
        print(f"\nLayer {layer_idx}:")
        for brick in layer:
            brick_key = (layer_idx, brick)
            n_terms = len(brick_terms[brick_key])
            total_terms_assigned += n_terms
            print(f"  Brick {brick}: {n_terms} terms")

    print(f"\nTotal terms in Hamiltonian: {len(hamiltonian_terms)}")
    print(f"Total terms assigned: {total_terms_assigned}")

    if total_terms_assigned == len(hamiltonian_terms):
        print("✓ All terms assigned!")
    else:
        print(f"⚠ Missing {len(hamiltonian_terms) - total_terms_assigned} terms!")

    return brick_layers, brick_terms


if __name__ == "__main__":
    n_qubits = 40
    d = 4

    brick_layers = create_two_layer_bricks(n_qubits, d)

    print("Two-layer brick structure:")
    print(f"System: {n_qubits} qubits, d={d}, {n_qubits//d} sites")
    print(f"Number of layers: {len(brick_layers)}")

    for layer_idx, layer in enumerate(brick_layers):
        print(f"\nLayer {layer_idx}: {len(layer)} bricks")
        for brick in layer:
            print(f"  Brick {brick}: qubits [{brick[0]}, {brick[1]}), sites [{brick[0]//d}, {brick[1]//d})")
