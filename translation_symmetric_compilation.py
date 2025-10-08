import numpy as np
import stim
from typing import List, Tuple, Dict
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Circuit, CircBox, Qubit, OpType
from pytket.transform import Transform
from pytket.passes import RebaseCustom
from algebraic_partitioning import diagonalizing_clifford


def pauli_string_to_stim(pauli_string: QubitPauliString, n_qubits: int) -> stim.PauliString:
    pauli_list = [0] * n_qubits
    pauli_dict = pauli_string.to_dict()

    for qubit, pauli in pauli_dict.items():
        q_idx = qubit.index[0]
        if pauli == Pauli.X:
            pauli_list[q_idx] = 1
        elif pauli == Pauli.Y:
            pauli_list[q_idx] = 2
        elif pauli == Pauli.Z:
            pauli_list[q_idx] = 3

    return stim.PauliString(pauli_list)


def combine_angles_after_conjugation(
    pauli_block: List[QubitPauliString],
    angles: List[float],
    clifford_circuit: Circuit
) -> Dict[Tuple[int, ...], float]:
    k = clifford_circuit.n_qubits

    tableau = stim.Tableau(k)
    for cmd in clifford_circuit:
        op_type = cmd.op.type
        qubits = [q.index[0] for q in cmd.qubits]

        if op_type == OpType.H:
            tableau.append(stim.Tableau.from_named_gate("H"), qubits)
        elif op_type == OpType.S:
            tableau.append(stim.Tableau.from_named_gate("S"), qubits)
        elif op_type == OpType.Sdg:
            tableau.append(stim.Tableau.from_named_gate("S_DAG"), qubits)
        elif op_type == OpType.CX:
            tableau.append(stim.Tableau.from_named_gate("CX"), qubits)
        elif op_type == OpType.V:
            tableau.append(stim.Tableau.from_named_gate("SQRT_X"), qubits)
        elif op_type == OpType.Vdg:
            tableau.append(stim.Tableau.from_named_gate("SQRT_X_DAG"), qubits)

    z_support_to_angle = {}

    for pauli, theta in zip(pauli_block, angles):
        stim_pauli = pauli_string_to_stim(pauli, k)
        transformed = tableau(stim_pauli)

        z_support = tuple(q for q in range(k) if transformed[q] == 3)

        if z_support:
            sign = 1.0 if transformed.sign == 1 else -1.0
            effective_theta = theta * sign

            if z_support in z_support_to_angle:
                z_support_to_angle[z_support] += effective_theta
            else:
                z_support_to_angle[z_support] = effective_theta

    return z_support_to_angle


def apply_parity_gadget(circuit: Circuit, theta: float, support: Tuple[int, ...]):
    if not support:
        return

    support_list = list(support)
    pivot = support_list[0]

    for q in support_list[1:]:
        circuit.CX(q, pivot)

    angle_in_pi = 2.0 * float(np.real(theta)) / np.pi
    circuit.Rz(angle_in_pi, pivot)

    for q in reversed(support_list[1:]):
        circuit.CX(q, pivot)


def build_brick(pauli_block: List[QubitPauliString], angles: List[float], k: int, enforce_connectivity: bool = True) -> Circuit:
    U = diagonalizing_clifford(pauli_block, k)

    brick = Circuit(k)

    for cmd in U:
        qubits = [q.index[0] for q in cmd.qubits]
        brick.add_gate(cmd.op.type, qubits)

    supports_to_angle = combine_angles_after_conjugation(pauli_block, angles, U)

    for support, theta in supports_to_angle.items():
        apply_parity_gadget(brick, theta, support)

    U_dagger = U.dagger()
    for cmd in U_dagger:
        qubits = [q.index[0] for q in cmd.qubits]
        brick.add_gate(cmd.op.type, qubits)

    Transform.RemoveRedundancies().apply(brick)

    if enforce_connectivity:
        from pytket.routing import Architecture
        from pytket.device import Device
        from pytket.passes import DefaultMappingPass
        linear_arch = Architecture([(i, i+1) for i in range(k - 1)])
        device = Device({}, {}, linear_arch)
        routing_pass = DefaultMappingPass(device)
        routing_pass.apply(brick)

    return brick


def tile_layer(N: int, brick: Circuit, k: int, offset: int) -> Circuit:
    top = Circuit(N)
    box = CircBox(brick)

    i = offset
    while i + k <= N:
        qubits = list(range(i, i + k))
        top.add_barrier(qubits)

        for cmd in brick:
            original_qubits = [q.index[0] for q in cmd.qubits]
            mapped_qubits = [qubits[q] for q in original_qubits]

            params = cmd.op.params
            if len(params) == 1:
                top.add_gate(cmd.op.type, params[0], mapped_qubits)
            elif len(params) > 1:
                top.add_gate(cmd.op.type, params, mapped_qubits)
            else:
                top.add_gate(cmd.op.type, mapped_qubits)

        top.add_barrier(qubits)
        i += k

    return top


def construct_translation_symmetric_trotter_step(
    brick_terms_dict: Dict[Tuple[int, Tuple[int, int]], List[Tuple[QubitPauliString, float]]],
    brick_layers: List[List[Tuple[int, int]]],
    k: int,
    n_qubits: int
) -> Circuit:

    full_circuit = Circuit(n_qubits)

    for layer_idx, layer in enumerate(brick_layers):
        representative_brick = layer[0]
        brick_key = (layer_idx, representative_brick)

        if brick_key not in brick_terms_dict or not brick_terms_dict[brick_key]:
            continue

        terms = brick_terms_dict[brick_key]
        pauli_block = [term[0] for term in terms]
        angles = [term[1] for term in terms]

        brick_start = representative_brick[0]
        brick = build_brick(pauli_block, angles, k)

        offset = brick_start
        layer_circuit = tile_layer(n_qubits, brick, k, offset)

        for cmd in layer_circuit:
            if cmd.op.type == OpType.Barrier:
                continue

            qubits = [q.index[0] for q in cmd.qubits]
            params = cmd.op.params

            if len(params) == 1:
                full_circuit.add_gate(cmd.op.type, params[0], qubits)
            elif len(params) > 1:
                full_circuit.add_gate(cmd.op.type, params, qubits)
            else:
                full_circuit.add_gate(cmd.op.type, qubits)

    return full_circuit
