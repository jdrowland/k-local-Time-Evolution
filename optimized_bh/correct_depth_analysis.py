from pytket.circuit import Circuit, OpType


def get_two_qubit_depth(circuit: Circuit, n_qubits: int) -> int:
    qubit_next_available_time = [0] * n_qubits

    for cmd in circuit:
        if len(cmd.qubits) == 2:
            q0 = cmd.qubits[0].index[0]
            q1 = cmd.qubits[1].index[0]

            earliest_time = max(qubit_next_available_time[q0], qubit_next_available_time[q1])

            qubit_next_available_time[q0] = earliest_time + 1
            qubit_next_available_time[q1] = earliest_time + 1

    return max(qubit_next_available_time) if qubit_next_available_time else 0
