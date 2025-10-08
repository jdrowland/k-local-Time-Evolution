import sys
sys.path.append('..')

from typing import List, Tuple
from pytket.pauli import QubitPauliString, Pauli
from pytket.circuit import Circuit
from pytket.routing import Architecture
from pytket.device import Device
from pytket.passes import DefaultMappingPass

from two_layer_brick_structure import create_two_layer_bricks, assign_terms_to_two_layer_bricks
from utils import remap_pauli_string_to_brick


def apply_pauli_exp_term(circuit: Circuit, pauli_string: QubitPauliString, theta: float) -> None:
    """
    Apply exp(-i * theta * PauliString) directly to the circuit.
    Uses pytket's pauli_exp_box or manual decomposition.
    """
    # Get the qubits involved
    pauli_dict = pauli_string.to_dict()

    if len(pauli_dict) == 0:
        return  # Identity, do nothing

    # For single-qubit terms, just apply rotation
    if len(pauli_dict) == 1:
        qubit, pauli = list(pauli_dict.items())[0]
        q_idx = qubit.index[0]
        if pauli == Pauli.X:
            circuit.Rx(2 * theta, q_idx)
        elif pauli == Pauli.Y:
            circuit.Ry(2 * theta, q_idx)
        elif pauli == Pauli.Z:
            circuit.Rz(2 * theta, q_idx)
        return

    # For multi-qubit terms, use basis transformation + controlled rotation
    # This is the standard Pauli gadget decomposition
    qubits = sorted(pauli_dict.keys(), key=lambda q: q.index[0])
    qubit_indices = [q.index[0] for q in qubits]

    # Transform to Z basis
    for qubit in qubits:
        pauli_type = pauli_dict[qubit]
        q_idx = qubit.index[0]
        if pauli_type == Pauli.X:
            circuit.H(q_idx)
        elif pauli_type == Pauli.Y:
            circuit.Rx(1.5708, q_idx)  # π/2

    # Apply CNOT ladder
    for i in range(len(qubit_indices) - 1):
        circuit.CX(qubit_indices[i], qubit_indices[i+1])

    # Apply Z rotation on last qubit
    circuit.Rz(2 * theta, qubit_indices[-1])

    # Uncompute CNOT ladder
    for i in range(len(qubit_indices) - 2, -1, -1):
        circuit.CX(qubit_indices[i], qubit_indices[i+1])

    # Uncompute basis transformation
    for qubit in qubits:
        pauli_type = pauli_dict[qubit]
        q_idx = qubit.index[0]
        if pauli_type == Pauli.X:
            circuit.H(q_idx)
        elif pauli_type == Pauli.Y:
            circuit.Rx(-1.5708, q_idx)  # -π/2


def construct_direct_term_trotter(
    hamiltonian_terms: List[Tuple[QubitPauliString, float]],
    n_qubits: int,
    d: int,
    time: float,
    enforce_connectivity: bool = True
) -> Circuit:
    """
    2-layer brick structure with brick-by-brick compilation.
    Apply each term directly without Clifford diagonalization, but compile each brick independently.

    This is geometrically structured (2 layers) but algebraically naive (no commutator grouping).
    """
    from pytket.circuit import Qubit, OpType

    brick_layers = create_two_layer_bricks(n_qubits, d)
    brick_terms_dict = assign_terms_to_two_layer_bricks(hamiltonian_terms, brick_layers)

    full_circuit = Circuit(n_qubits)

    for layer_idx, layer in enumerate(brick_layers):
        # For translation symmetry, build one representative brick
        representative_brick = layer[0]
        brick_key = (layer_idx, representative_brick)
        terms_in_brick = brick_terms_dict[brick_key]

        if not terms_in_brick:
            continue

        brick_start, brick_end = representative_brick
        k = brick_end - brick_start

        # Remap terms to brick-local coordinates
        brick_circuit = Circuit(k)
        for pauli_string, coeff in terms_in_brick:
            remapped = remap_pauli_string_to_brick(pauli_string, brick_start, brick_end)
            if remapped:
                theta = float((coeff * time).real)
                apply_pauli_exp_term(brick_circuit, remapped, theta)

        # Route brick to linear connectivity
        if enforce_connectivity:
            linear_arch = Architecture([(i, i+1) for i in range(k - 1)])
            device = Device({}, {}, linear_arch)
            routing_pass = DefaultMappingPass(device)
            routing_pass.apply(brick_circuit)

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
                    full_circuit.add_gate(cmd.op.type, params[0], mapped_qubits)
                elif len(params) > 1:
                    full_circuit.add_gate(cmd.op.type, params, mapped_qubits)
                else:
                    full_circuit.add_gate(cmd.op.type, mapped_qubits)

    return full_circuit
