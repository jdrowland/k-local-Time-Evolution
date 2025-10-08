import h5py
import numpy as np
import matplotlib.pyplot as plt
import sys
sys.path.append('..')

from pytket.circuit import OpType
from k_local_trotter import construct_trotter_step
from optimized_trotter_step import construct_optimized_trotter_step
from correct_depth_analysis import get_two_qubit_depth
from utils import parse_openfermion_hamiltonian


def plot_routing_comparison():
    print("="*80)
    print("DEPTH SCALING: WITH vs WITHOUT ROUTING")
    print("="*80)

    hdf5_file = '../BH_D-1_d-4.hdf5'
    encoding = 'unary'
    U = 10
    d = 4
    time = 0.1

    Lx_values = [2, 3, 4, 5, 6, 8, 10]

    results = {
        'k_local_no_routing': {'n_qubits': [], 'cx_depth': []},
        'k_local_with_routing': {'n_qubits': [], 'cx_depth': []},
        'k_opt_no_routing': {'n_qubits': [], 'cx_depth': []},
        'k_opt_with_routing': {'n_qubits': [], 'cx_depth': []},
    }

    print(f"\n{'Lx':<6} {'N':<6} {'k-Local (no routing)':<22} {'k-Local (with routing)':<24} {'k-Opt (no routing)':<20} {'k-Opt (with routing)':<22}")
    print("-" * 120)

    for Lx in Lx_values:
        key = f'bh_graph-1D-grid-nonpbc-qubitnodes_Lx-{Lx}_U-{U}_enc-{encoding}_d-{d}'

        try:
            with h5py.File(hdf5_file, 'r') as f:
                if key not in f:
                    print(f"Skipping Lx={Lx}: key not found")
                    continue

                dataset = f[key]
                ham_str = dataset[()].decode('utf-8')
                hamiltonian_terms = parse_openfermion_hamiltonian(ham_str)

            n_qubits = max(max(q.index[0] for q in term[0].to_dict().keys()) for term in hamiltonian_terms) + 1

            circuit_klocal_no = construct_trotter_step(hamiltonian_terms, n_qubits, 8, time, enforce_connectivity=False)
            cx_depth_klocal_no = get_two_qubit_depth(circuit_klocal_no, n_qubits)

            circuit_klocal_yes = construct_trotter_step(hamiltonian_terms, n_qubits, 8, time, enforce_connectivity=True)
            cx_depth_klocal_yes = get_two_qubit_depth(circuit_klocal_yes, n_qubits)

            circuit_kopt_no = construct_optimized_trotter_step(hamiltonian_terms, n_qubits, d, time, enforce_connectivity=False)
            cx_depth_kopt_no = get_two_qubit_depth(circuit_kopt_no, n_qubits)

            circuit_kopt_yes = construct_optimized_trotter_step(hamiltonian_terms, n_qubits, d, time, enforce_connectivity=True)
            cx_depth_kopt_yes = get_two_qubit_depth(circuit_kopt_yes, n_qubits)

            results['k_local_no_routing']['n_qubits'].append(n_qubits)
            results['k_local_no_routing']['cx_depth'].append(cx_depth_klocal_no)
            results['k_local_with_routing']['n_qubits'].append(n_qubits)
            results['k_local_with_routing']['cx_depth'].append(cx_depth_klocal_yes)
            results['k_opt_no_routing']['n_qubits'].append(n_qubits)
            results['k_opt_no_routing']['cx_depth'].append(cx_depth_kopt_no)
            results['k_opt_with_routing']['n_qubits'].append(n_qubits)
            results['k_opt_with_routing']['cx_depth'].append(cx_depth_kopt_yes)

            print(f"{Lx:<6} {n_qubits:<6} {cx_depth_klocal_no:<22} {cx_depth_klocal_yes:<24} {cx_depth_kopt_no:<20} {cx_depth_kopt_yes:<22}")

        except Exception as e:
            print(f"Error for Lx={Lx}: {e}")
            continue

    plt.figure(figsize=(12, 8))

    plt.plot(results['k_local_no_routing']['n_qubits'], results['k_local_no_routing']['cx_depth'],
             'o-', markersize=8, linewidth=2, label='k-Local (no routing)', color='blue')
    plt.plot(results['k_local_with_routing']['n_qubits'], results['k_local_with_routing']['cx_depth'],
             'o--', markersize=8, linewidth=2, label='k-Local (with routing)', color='blue', alpha=0.6)

    plt.plot(results['k_opt_no_routing']['n_qubits'], results['k_opt_no_routing']['cx_depth'],
             '*-', markersize=12, linewidth=3, label='k-Local optimized (no routing)', color='red')
    plt.plot(results['k_opt_with_routing']['n_qubits'], results['k_opt_with_routing']['cx_depth'],
             '*--', markersize=12, linewidth=3, label='k-Local optimized (with routing)', color='red', alpha=0.6)

    plt.xlabel('Number of qubits (N)', fontsize=14)
    plt.ylabel('2-qubit gate depth', fontsize=14)
    plt.title('Circuit Depth: Impact of Linear Connectivity Routing', fontsize=16)
    plt.legend(fontsize=11, loc='upper left')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig('../plots/depth_with_routing_comparison.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to ../plots/depth_with_routing_comparison.png")


if __name__ == "__main__":
    plot_routing_comparison()
