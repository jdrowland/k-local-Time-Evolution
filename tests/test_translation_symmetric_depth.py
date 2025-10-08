import h5py
import sys
sys.path.append('..')

from translation_symmetric_compilation import construct_translation_symmetric_trotter_step
from optimized_bh.two_layer_brick_structure import create_two_layer_bricks, assign_terms_to_two_layer_bricks
from optimized_bh.translation_symmetric_grouping_v2 import translation_symmetric_grouping_correct
from optimized_bh.correct_depth_analysis import get_two_qubit_depth
from utils import parse_openfermion_hamiltonian


def test_translation_symmetric_scaling():
    print("="*80)
    print("TESTING TRANSLATION-SYMMETRIC BRICK TILING (NO SPURIOUS N-SCALING)")
    print("="*80)

    hdf5_file = '../BH_D-1_d-4.hdf5'
    encoding = 'unary'
    U = 10
    d = 4
    k = 8

    Lx_values = [2, 3, 4, 5, 6, 8, 10]

    print(f"\n{'Lx':<6} {'N':<6} {'2q-Depth':<10} {'Depth/Site':<12}")
    print("-" * 50)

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

            brick_layers = create_two_layer_bricks(n_qubits, d)
            brick_terms_dict = assign_terms_to_two_layer_bricks(hamiltonian_terms, brick_layers)
            grouped_terms = translation_symmetric_grouping_correct(brick_terms_dict, brick_layers, d)

            brick_terms_with_time = {}
            time = 0.1
            for brick_key, groups in grouped_terms.items():
                all_terms = []
                for group in groups:
                    for pauli_string, coeff in group:
                        all_terms.append((pauli_string, coeff * time))
                brick_terms_with_time[brick_key] = all_terms

            circuit = construct_translation_symmetric_trotter_step(
                brick_terms_with_time,
                brick_layers,
                k,
                n_qubits
            )

            depth = get_two_qubit_depth(circuit, n_qubits)
            depth_per_site = depth / Lx

            print(f"{Lx:<6} {n_qubits:<6} {depth:<10} {depth_per_site:<12.1f}")

        except Exception as e:
            print(f"Error for Lx={Lx}: {e}")
            import traceback
            traceback.print_exc()
            continue


if __name__ == "__main__":
    test_translation_symmetric_scaling()
