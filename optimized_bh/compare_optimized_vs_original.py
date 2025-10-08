import h5py
import time as timer
import sys
sys.path.append('..')

from pytket.circuit import OpType
from k_local_trotter import construct_trotter_step
from optimized_trotter_step import construct_optimized_trotter_step
from correct_depth_analysis import get_two_qubit_depth
from utils import parse_openfermion_hamiltonian


def compare():
    print("="*80)
    print("COMPARISON: ORIGINAL vs OPTIMIZED BOSE-HUBBARD COMPILATION")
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

        print(f"\n{'='*80}")
        print("ORIGINAL APPROACH (k=8 generic bricks)")
        print(f"{'='*80}")

        start = timer.time()
        circuit_original = construct_trotter_step(hamiltonian_terms, n_qubits, 8, time, enforce_connectivity=False)
        time_original = timer.time() - start

        cx_count_original = circuit_original.n_gates_of_type(OpType.CX)
        cx_depth_original = get_two_qubit_depth(circuit_original, n_qubits)

        print(f"Compilation time: {time_original:.2f}s")
        print(f"Total gates: {circuit_original.n_gates}")
        print(f"CX count: {cx_count_original}")
        print(f"CX depth: {cx_depth_original}")

        print(f"\n{'='*80}")
        print("OPTIMIZED APPROACH (2 site-aligned layers + translation symmetry)")
        print(f"{'='*80}")

        start = timer.time()
        circuit_optimized = construct_optimized_trotter_step(hamiltonian_terms, n_qubits, d, time, enforce_connectivity=False)
        time_optimized = timer.time() - start

        cx_count_optimized = circuit_optimized.n_gates_of_type(OpType.CX)
        cx_depth_optimized = get_two_qubit_depth(circuit_optimized, n_qubits)

        print(f"Compilation time: {time_optimized:.2f}s")
        print(f"Total gates: {circuit_optimized.n_gates}")
        print(f"CX count: {cx_count_optimized}")
        print(f"CX depth: {cx_depth_optimized}")

        print(f"\n{'='*80}")
        print("IMPROVEMENTS")
        print(f"{'='*80}")

        print(f"Compilation speedup: {time_original/time_optimized:.1f}x")
        print(f"Layers reduced: 8 → 2 ({(1-2/8)*100:.0f}% reduction)")
        print(f"CX count: {cx_count_original} → {cx_count_optimized} ({(cx_count_original-cx_count_optimized)/cx_count_original*100:.1f}% reduction)")
        print(f"CX depth: {cx_depth_original} → {cx_depth_optimized} ({(cx_depth_original-cx_depth_optimized)/cx_depth_original*100:.1f}% reduction)")


if __name__ == "__main__":
    compare()
