import sys
sys.path.append('..')

from typing import List, Tuple
from pytket.pauli import QubitPauliString
from pytket.circuit import Circuit, OpType

from two_layer_brick_structure import create_two_layer_bricks, assign_terms_to_two_layer_bricks
from translation_symmetric_grouping_v2 import translation_symmetric_grouping_correct
from translation_symmetric_compilation import build_brick
from utils import remap_pauli_string_to_brick


def construct_optimized_trotter_step(hamiltonian_terms: List[Tuple[QubitPauliString, float]],
                                     n_qubits: int,
                                     d: int,
                                     time: float,
                                     enforce_connectivity: bool = True) -> Circuit:
    brick_layers = create_two_layer_bricks(n_qubits, d)
    brick_terms_dict = assign_terms_to_two_layer_bricks(hamiltonian_terms, brick_layers)
    grouped_terms = translation_symmetric_grouping_correct(brick_terms_dict, brick_layers, d)

    circuit = Circuit(n_qubits)

    for layer_idx, layer in enumerate(brick_layers):
        representative_brick = layer[0]
        brick_key = (layer_idx, representative_brick)

        if brick_key not in grouped_terms or not grouped_terms[brick_key]:
            continue

        brick_start, brick_end = representative_brick
        k = brick_end - brick_start

        # Remap terms to brick-local coordinates for representative brick
        all_terms_for_brick = []
        for group in grouped_terms[brick_key]:
            for pauli_string, coeff in group:
                remapped = remap_pauli_string_to_brick(pauli_string, brick_start, brick_end)
                if remapped:
                    all_terms_for_brick.append((remapped, coeff * time))

        if not all_terms_for_brick:
            continue

        pauli_block = [term[0] for term in all_terms_for_brick]
        angles = [term[1] for term in all_terms_for_brick]

        # Build brick with connectivity enforcement
        brick_circuit = build_brick(pauli_block, angles, k, enforce_connectivity=enforce_connectivity)

        # Tile brick across all positions in layer
        for brick in layer:
            brick_start, brick_end = brick

            for cmd in brick_circuit:
                if cmd.op.type == OpType.Barrier:
                    continue

                original_qubits = [q.index[0] for q in cmd.qubits]
                mapped_qubits = [brick_start + q for q in original_qubits]

                params = cmd.op.params
                if len(params) == 1:
                    circuit.add_gate(cmd.op.type, params[0], mapped_qubits)
                elif len(params) > 1:
                    circuit.add_gate(cmd.op.type, params, mapped_qubits)
                else:
                    circuit.add_gate(cmd.op.type, mapped_qubits)

    return circuit
