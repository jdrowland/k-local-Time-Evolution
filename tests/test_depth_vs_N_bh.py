import numpy as np
import matplotlib.pyplot as plt
import h5py
import sys
sys.path.append('..')
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit
from k_local_trotter import construct_trotter_step


def parse_bh_hamiltonian(hamiltonian_string):
    lines = hamiltonian_string.decode('utf-8').strip().split('\n')

    terms = []

    for line in lines:
        parts = line.strip().split('[')

        if len(parts) < 2:
            continue

        coeff_str = parts[0].strip()
        if coeff_str.endswith('+'):
            coeff_str = coeff_str[:-1].strip()

        if coeff_str.startswith('(') and ')' in coeff_str:
            coeff_str = coeff_str.split(')')[0] + ')'

        try:
            coeff = complex(coeff_str) if 'j' in coeff_str else float(coeff_str)
            coeff = float(np.real(coeff))
        except:
            continue

        pauli_str = parts[1].split(']')[0].strip()

        if not pauli_str:
            continue

        pauli_dict = {}
        tokens = pauli_str.split()

        for token in tokens:
            pauli_type = token[0]
            qubit_idx = int(token[1:])

            if pauli_type == 'X':
                pauli_dict[Qubit(qubit_idx)] = Pauli.X
            elif pauli_type == 'Y':
                pauli_dict[Qubit(qubit_idx)] = Pauli.Y
            elif pauli_type == 'Z':
                pauli_dict[Qubit(qubit_idx)] = Pauli.Z

        if pauli_dict:
            qps = QubitPauliString(pauli_dict)
            terms.append((qps, coeff))

    return terms


def get_bh_hamiltonian(hdf5_file, Lx, U, encoding='gray', d=4):
    key = f'bh_graph-1D-grid-nonpbc-qubitnodes_Lx-{Lx}_U-{U}_enc-{encoding}_d-{d}'

    with h5py.File(hdf5_file, 'r') as f:
        if key not in f:
            raise KeyError(f"Key {key} not found in HDF5 file")
        hamiltonian_string = f[key][()]

    terms = parse_bh_hamiltonian(hamiltonian_string)

    max_qubit = 0
    for qps, _ in terms:
        for qubit in qps.to_dict().keys():
            max_qubit = max(max_qubit, qubit.index[0])

    n_qubits = max_qubit + 1

    return terms, n_qubits


def test_depth_vs_N():
    hdf5_file = '../BH_D-1_d-4.hdf5'
    k = 4
    U = 10
    encoding = 'gray'
    d = 4
    time = 0.1

    Lx_values = [2, 3, 4, 6, 8, 10, 12, 14, 16, 18, 20]
    depths = []
    n_qubits_list = []
    n_gates_list = []

    print(f"Testing depth vs N for Bose-Hubbard with k={k}, U={U}, d={d}, encoding={encoding}")
    print(f"{'Lx':<6} {'n_qubits':<10} {'depth':<8} {'n_gates':<10}")
    print("-" * 40)

    for Lx in Lx_values:
        try:
            terms, n_qubits = get_bh_hamiltonian(hdf5_file, Lx, U, encoding, d)

            circuit = construct_trotter_step(
                terms,
                n_qubits,
                k,
                time,
                enforce_connectivity=False
            )

            depth = circuit.depth()
            n_gates = circuit.n_gates

            depths.append(depth)
            n_qubits_list.append(n_qubits)
            n_gates_list.append(n_gates)

            print(f"{Lx:<6} {n_qubits:<10} {depth:<8} {n_gates:<10}")

        except KeyError as e:
            print(f"Skipping Lx={Lx}: {e}")
            continue

    plt.figure(figsize=(12, 5))

    plt.subplot(1, 2, 1)
    plt.plot(n_qubits_list, depths, 'o-', markersize=8, linewidth=2)
    plt.axhline(y=np.mean(depths), color='r', linestyle='--',
                label=f'Mean depth = {np.mean(depths):.1f}')
    plt.xlabel('Number of qubits (N)', fontsize=14)
    plt.ylabel('Circuit depth', fontsize=14)
    plt.title(f'Depth vs N (k={k}, Bose-Hubbard)', fontsize=16)
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)

    plt.subplot(1, 2, 2)
    plt.plot(n_qubits_list, n_gates_list, 'o-', markersize=8, linewidth=2, color='green')
    plt.xlabel('Number of qubits (N)', fontsize=14)
    plt.ylabel('Number of gates', fontsize=14)
    plt.title(f'Gate count vs N (k={k}, Bose-Hubbard)', fontsize=16)
    plt.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('../plots/depth_vs_N_bose_hubbard.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to ../plots/depth_vs_N_bose_hubbard.png")

    print(f"\nDepth statistics:")
    print(f"  Mean: {np.mean(depths):.2f}")
    print(f"  Std: {np.std(depths):.2f}")
    print(f"  Min: {np.min(depths)}")
    print(f"  Max: {np.max(depths)}")

    if np.std(depths) / np.mean(depths) < 0.2:
        print(f"\n✓ Depth is approximately constant (CV = {np.std(depths) / np.mean(depths):.3f} < 0.2)")
    else:
        print(f"\n✗ Depth varies significantly (CV = {np.std(depths) / np.mean(depths):.3f})")


if __name__ == "__main__":
    test_depth_vs_N()
