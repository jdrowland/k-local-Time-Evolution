import h5py
import numpy as np
import matplotlib.pyplot as plt
import sys
sys.path.append('..')

from pytket.circuit import OpType
from k_local_trotter import construct_trotter_step
from optimized_trotter_step import construct_optimized_trotter_step
from direct_term_trotter import construct_direct_term_trotter
from correct_depth_analysis import get_two_qubit_depth
from utils import parse_openfermion_hamiltonian, naive_term_by_term, global_greedy_grouping, same_qubit_grouping


def plot_depth_scaling():
    print("="*80)
    print("DEPTH SCALING COMPARISON: ALL METHODS vs N")
    print("="*80)

    hdf5_file = '../BH_D-1_d-4.hdf5'
    encoding = 'unary'
    U = 10
    d = 4
    time = 0.1

    Lx_values = [2, 3, 4, 5, 6, 8, 10]

    results = {
        'naive': {'n_qubits': [], 'cx_depth': []},
        'global': {'n_qubits': [], 'cx_depth': []},
        'same_qubit': {'n_qubits': [], 'cx_depth': []},
        'k_local': {'n_qubits': [], 'cx_depth': []},
        'k_local_opt': {'n_qubits': [], 'cx_depth': []},
        'direct_term': {'n_qubits': [], 'cx_depth': []},
    }

    print(f"\n{'Lx':<6} {'N':<6} {'Naive':<8} {'Global':<8} {'Same-Q':<8} {'k-Local':<10} {'k-Opt':<8} {'Direct':<8}")
    print("-" * 80)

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

            circuit_naive = naive_term_by_term(hamiltonian_terms, n_qubits, time, enforce_routing=True)
            cx_depth_naive = get_two_qubit_depth(circuit_naive, n_qubits)

            circuit_global = global_greedy_grouping(hamiltonian_terms, n_qubits, time, enforce_routing=True)
            cx_depth_global = get_two_qubit_depth(circuit_global, n_qubits)

            circuit_same = same_qubit_grouping(hamiltonian_terms, n_qubits, time, enforce_routing=True)
            cx_depth_same = get_two_qubit_depth(circuit_same, n_qubits)

            circuit_klocal = construct_trotter_step(hamiltonian_terms, n_qubits, 8, time, enforce_connectivity=True)
            cx_depth_klocal = get_two_qubit_depth(circuit_klocal, n_qubits)

            circuit_kopt = construct_optimized_trotter_step(hamiltonian_terms, n_qubits, d, time, enforce_connectivity=True)
            cx_depth_kopt = get_two_qubit_depth(circuit_kopt, n_qubits)

            circuit_direct = construct_direct_term_trotter(hamiltonian_terms, n_qubits, d, time, enforce_connectivity=True)
            cx_depth_direct = get_two_qubit_depth(circuit_direct, n_qubits)

            results['naive']['n_qubits'].append(n_qubits)
            results['naive']['cx_depth'].append(cx_depth_naive)
            results['global']['n_qubits'].append(n_qubits)
            results['global']['cx_depth'].append(cx_depth_global)
            results['same_qubit']['n_qubits'].append(n_qubits)
            results['same_qubit']['cx_depth'].append(cx_depth_same)
            results['k_local']['n_qubits'].append(n_qubits)
            results['k_local']['cx_depth'].append(cx_depth_klocal)
            results['k_local_opt']['n_qubits'].append(n_qubits)
            results['k_local_opt']['cx_depth'].append(cx_depth_kopt)
            results['direct_term']['n_qubits'].append(n_qubits)
            results['direct_term']['cx_depth'].append(cx_depth_direct)

            print(f"{Lx:<6} {n_qubits:<6} {cx_depth_naive:<8} {cx_depth_global:<8} {cx_depth_same:<8} {cx_depth_klocal:<10} {cx_depth_kopt:<8} {cx_depth_direct:<8}")

        except Exception as e:
            print(f"Error for Lx={Lx}: {e}")
            continue

    plt.figure(figsize=(12, 8))

    plt.plot(results['naive']['n_qubits'], results['naive']['cx_depth'],
             'o-', markersize=8, linewidth=2, label='Naive (term-by-term)')
    plt.plot(results['global']['n_qubits'], results['global']['cx_depth'],
             's-', markersize=8, linewidth=2, label='Global grouping')
    plt.plot(results['same_qubit']['n_qubits'], results['same_qubit']['cx_depth'],
             '^-', markersize=8, linewidth=2, label='Same-qubit grouping')
    plt.plot(results['k_local']['n_qubits'], results['k_local']['cx_depth'],
             'd-', markersize=8, linewidth=2, label='k-Local (generic, k=8)')
    plt.plot(results['k_local_opt']['n_qubits'], results['k_local_opt']['cx_depth'],
             '*-', markersize=12, linewidth=3, label='k-Local optimized (2-layer)', color='red')
    plt.plot(results['direct_term']['n_qubits'], results['direct_term']['cx_depth'],
             'v-', markersize=8, linewidth=2, label='Direct term (2-layer, brick-by-brick)', color='purple')

    plt.xlabel('Number of qubits (N)', fontsize=14)
    plt.ylabel('2-qubit gate depth', fontsize=14)
    plt.title('Circuit Depth Scaling with Linear Connectivity Routing', fontsize=16)
    plt.legend(fontsize=11, loc='upper left')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig('../plots/depth_scaling_all_methods.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to ../plots/depth_scaling_all_methods.png")


if __name__ == "__main__":
    plot_depth_scaling()
