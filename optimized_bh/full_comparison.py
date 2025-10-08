import h5py
import sys
sys.path.append('..')

from pytket.circuit import OpType
from k_local_trotter import construct_trotter_step
from optimized_trotter_step import construct_optimized_trotter_step
from correct_depth_analysis import get_two_qubit_depth
from utils import parse_openfermion_hamiltonian, naive_term_by_term, global_greedy_grouping, same_qubit_grouping


def full_comparison():
    print("="*80)
    print("COMPREHENSIVE BOSE-HUBBARD TROTTERIZATION COMPARISON")
    print("="*80)

    with h5py.File('../BH_D-1_d-4.hdf5', 'r') as f:
        key = 'bh_graph-1D-grid-nonpbc-qubitnodes_Lx-10_U-10_enc-unary_d-4'

        dataset = f[key]
        ham_str = dataset[()].decode('utf-8')
        hamiltonian_terms = parse_openfermion_hamiltonian(ham_str)

        n_qubits = max(max(q.index[0] for q in term[0].to_dict().keys()) for term in hamiltonian_terms) + 1
        d = 4
        time = 0.1

        print(f"\nSystem: {n_qubits} qubits, d={d}, {n_qubits//d} sites")
        print(f"Hamiltonian: {len(hamiltonian_terms)} terms")

        methods = [
            ("1. Naive (term-by-term)", lambda: naive_term_by_term(hamiltonian_terms, n_qubits, time)),
            ("2. Global greedy grouping", lambda: global_greedy_grouping(hamiltonian_terms, n_qubits, time)),
            ("3. Same-qubit grouping", lambda: same_qubit_grouping(hamiltonian_terms, n_qubits, time)),
            ("4. k-Local (generic, k=8)", lambda: construct_trotter_step(hamiltonian_terms, n_qubits, 8, time, enforce_connectivity=False)),
            ("5. k-Local optimized (2 layers + translation symmetry)", lambda: construct_optimized_trotter_step(hamiltonian_terms, n_qubits, d, time, enforce_connectivity=False)),
        ]

        results = []

        for name, method in methods:
            print(f"\n{'='*80}")
            print(name)
            print(f"{'='*80}")

            circuit = method()

            total_gates = circuit.n_gates
            cx_count = circuit.n_gates_of_type(OpType.CX)
            total_depth = circuit.depth()
            cx_depth = get_two_qubit_depth(circuit, n_qubits)

            print(f"Total gates: {total_gates}")
            print(f"CX count: {cx_count}")
            print(f"Total depth: {total_depth}")
            print(f"CX depth: {cx_depth}")

            results.append({
                'name': name,
                'total_gates': total_gates,
                'cx_count': cx_count,
                'total_depth': total_depth,
                'cx_depth': cx_depth
            })

        print(f"\n{'='*80}")
        print("SUMMARY TABLE")
        print(f"{'='*80}")
        print(f"\n{'Method':<50} {'Gates':<8} {'CX':<8} {'CX Depth':<10}")
        print("-" * 80)

        for r in results:
            print(f"{r['name']:<50} {r['total_gates']:<8} {r['cx_count']:<8} {r['cx_depth']:<10}")

        print(f"\n{'='*80}")
        print("KEY FINDINGS")
        print(f"{'='*80}")

        best_cx_depth = min(r['cx_depth'] for r in results)
        best_method = [r for r in results if r['cx_depth'] == best_cx_depth][0]

        print(f"\nBest CX depth: {best_cx_depth} ({best_method['name']})")

        for r in results:
            if r != best_method:
                improvement = r['cx_depth'] / best_cx_depth
                print(f"  {improvement:.1f}x better than {r['name']}")


if __name__ == "__main__":
    full_comparison()
