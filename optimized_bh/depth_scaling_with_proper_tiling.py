import h5py
import numpy as np
import matplotlib.pyplot as plt
import sys
sys.path.append('..')

from pytket.circuit import Circuit, OpType
from correct_depth_analysis import get_two_qubit_depth
from two_layer_brick_structure import create_two_layer_bricks, assign_terms_to_two_layer_bricks
from translation_symmetric_grouping_v2 import translation_symmetric_grouping_correct
from translation_symmetric_compilation import build_brick
from utils import parse_openfermion_hamiltonian, naive_term_by_term, global_greedy_grouping, same_qubit_grouping, remap_pauli_string_to_brick


def k_local_with_translation_symmetric_tiling(hamiltonian_terms, n_qubits, d, time):
    brick_layers = create_two_layer_bricks(n_qubits, d)
    brick_terms_dict = assign_terms_to_two_layer_bricks(hamiltonian_terms, brick_layers)
    grouped_terms = translation_symmetric_grouping_correct(brick_terms_dict, brick_layers, d)

    full_circuit = Circuit(n_qubits)

    for layer_idx, layer in enumerate(brick_layers):
        representative_brick = layer[0]
        brick_key = (layer_idx, representative_brick)

        if brick_key not in grouped_terms or not grouped_terms[brick_key]:
            continue

        brick_start, brick_end = representative_brick
        k = brick_end - brick_start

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

        brick_circuit = build_brick(pauli_block, angles, k, enforce_connectivity=True)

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


def plot_depth_scaling_corrected():
    print("="*80)
    print("DEPTH SCALING: k-Local with PROPER Translation-Symmetric Compilation")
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
        'k_local_tiled': {'n_qubits': [], 'cx_depth': []},
    }

    print(f"\n{'Lx':<6} {'N':<6} {'Naive':<8} {'Global':<8} {'Same-Q':<8} {'k-Local (tiled)':<16}")
    print("-" * 70)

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

            circuit_k_tiled = k_local_with_translation_symmetric_tiling(hamiltonian_terms, n_qubits, d, time)
            cx_depth_k_tiled = get_two_qubit_depth(circuit_k_tiled, n_qubits)

            results['naive']['n_qubits'].append(n_qubits)
            results['naive']['cx_depth'].append(cx_depth_naive)
            results['global']['n_qubits'].append(n_qubits)
            results['global']['cx_depth'].append(cx_depth_global)
            results['same_qubit']['n_qubits'].append(n_qubits)
            results['same_qubit']['cx_depth'].append(cx_depth_same)
            results['k_local_tiled']['n_qubits'].append(n_qubits)
            results['k_local_tiled']['cx_depth'].append(cx_depth_k_tiled)

            print(f"{Lx:<6} {n_qubits:<6} {cx_depth_naive:<8} {cx_depth_global:<8} {cx_depth_same:<8} {cx_depth_k_tiled:<16}")

        except Exception as e:
            print(f"Error for Lx={Lx}: {e}")
            import traceback
            traceback.print_exc()
            continue

    plt.figure(figsize=(12, 8))

    plt.plot(results['naive']['n_qubits'], results['naive']['cx_depth'],
             'o-', markersize=8, linewidth=2, label='Naive (term-by-term, routed)')
    plt.plot(results['global']['n_qubits'], results['global']['cx_depth'],
             's-', markersize=8, linewidth=2, label='Global grouping (routed)')
    plt.plot(results['same_qubit']['n_qubits'], results['same_qubit']['cx_depth'],
             '^-', markersize=8, linewidth=2, label='Same-qubit grouping (routed)')
    plt.plot(results['k_local_tiled']['n_qubits'], results['k_local_tiled']['cx_depth'],
             '*-', markersize=12, linewidth=3, label='k-Local (translation-symmetric tiling)', color='red')

    if len(results['k_local_tiled']['cx_depth']) > 0:
        mean_k_tiled = np.mean(results['k_local_tiled']['cx_depth'][1:])
        plt.axhline(y=mean_k_tiled, color='red', linestyle='--', alpha=0.5,
                    label=f'k-Local mean = {mean_k_tiled:.0f}')

    plt.xlabel('Number of qubits (N)', fontsize=14)
    plt.ylabel('2-qubit gate depth', fontsize=14)
    plt.title('Circuit Depth Scaling: Translation-Symmetric vs Generic Routing', fontsize=16)
    plt.legend(fontsize=11, loc='upper left')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig('../plots/depth_scaling_all_methods.png', dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to ../plots/depth_scaling_all_methods.png")


if __name__ == "__main__":
    plot_depth_scaling_corrected()
