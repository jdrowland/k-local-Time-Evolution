from typing import List, Tuple
from pytket.pauli import QubitPauliString, Pauli
from pytket.circuit import Circuit, Qubit, OpType
from pytket.routing import Architecture
from pytket.device import Device
from pytket.passes import DefaultMappingPass

from geometric_partitioning import create_brick_layers, assign_terms_to_bricks
from algebraic_partitioning import greedy_commutator_grouping, apply_commuting_evolution
from utils import remap_pauli_string_to_brick


def construct_trotter_step(
    hamiltonian_terms: List[Tuple[QubitPauliString, float]],
    n_qubits: int,
    k: int,
    time: float,
    enforce_connectivity: bool = True
) -> Circuit:

    brick_layers = create_brick_layers(n_qubits, k)
    brick_terms = assign_terms_to_bricks(hamiltonian_terms, brick_layers)

    circuit = Circuit(n_qubits)

    for layer_idx in range(len(brick_layers)):
        layer = brick_layers[layer_idx]

        for brick in layer:
            brick_key = (layer_idx, brick)
            terms_in_brick = brick_terms[brick_key]

            if not terms_in_brick:
                continue

            brick_start, brick_end = brick
            brick_size = brick_end - brick_start

            # Remap terms to brick-local coordinates
            remapped_terms = []
            for pauli_string, coeff in terms_in_brick:
                remapped = remap_pauli_string_to_brick(pauli_string, brick_start, brick_end)
                if remapped:
                    remapped_terms.append((remapped, coeff * time))

            if not remapped_terms:
                continue

            # Group and compile brick locally
            groups = greedy_commutator_grouping(remapped_terms)

            brick_circuit = Circuit(brick_size)
            for group in groups:
                pauli_strings = [term[0] for term in group]
                thetas = [term[1] for term in group]

                evolution_circuit = apply_commuting_evolution(pauli_strings, thetas, brick_size)

                for command in evolution_circuit:
                    qubits = [q.index[0] for q in command.qubits]
                    params = command.op.params
                    if len(params) == 1:
                        brick_circuit.add_gate(command.op.type, params[0], qubits)
                    elif len(params) > 1:
                        brick_circuit.add_gate(command.op.type, params, qubits)
                    else:
                        brick_circuit.add_gate(command.op.type, qubits)

            # Route brick to linear connectivity
            if enforce_connectivity:
                linear_arch = Architecture([(i, i+1) for i in range(brick_size - 1)])
                device = Device({}, {}, linear_arch)
                routing_pass = DefaultMappingPass(device)
                routing_pass.apply(brick_circuit)

            # Add brick circuit to main circuit with offset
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


def construct_multi_trotter_steps(
    hamiltonian_terms: List[Tuple[QubitPauliString, float]],
    n_qubits: int,
    k: int,
    time: float,
    n_steps: int
) -> Circuit:

    step_time = time / n_steps
    circuit = Circuit(n_qubits)

    for step in range(n_steps):
        step_circuit = construct_trotter_step(hamiltonian_terms, n_qubits, k, step_time)
        for command in step_circuit:
            qubits = [q.index[0] for q in command.qubits]
            params = command.op.params
            if len(params) == 1:
                circuit.add_gate(command.op.type, params[0], qubits)
            elif len(params) > 1:
                circuit.add_gate(command.op.type, params, qubits)
            else:
                circuit.add_gate(command.op.type, qubits)

    return circuit
