# k-Local Time Evolution

Implementation of k-local time evolution for Hamiltonians with geometric locality.

## Installation

```bash
pip install -r requirements.txt
```

## Structure

### Core Modules

- `geometric_partitioning.py` - Brick-layer construction and term assignment
- `algebraic_partitioning.py` - Commutator grouping and Clifford diagonalization
- `k_local_trotter.py` - Main Trotterization routines
- `translation_symmetric_compilation.py` - Translation-symmetric compilation
- `utils.py` - Shared utility functions (parsing, benchmarking helpers)

### Tests

- `tests/test_diagonalization.py` - Clifford diagonalization correctness tests
- `tests/test_integration.py` - Integration tests for full pipeline
- `tests/test_exactness.py` - Exactness verification tests
- `tests/test_trotter_error_scaling.py` - Trotter error analysis

### Examples

- `example.py` - Heisenberg and transverse Ising examples

### Bose-Hubbard Optimizations

- `optimized_bh/` - Specialized optimizations for Bose-Hubbard Hamiltonians
  - `two_layer_brick_structure.py` - Site-aligned two-layer bricks
  - `translation_symmetric_grouping_v2.py` - Translation symmetry exploitation
  - `optimized_trotter_step.py` - Optimized Trotter compilation
  - `direct_term_trotter.py` - Term-by-term brick compilation
  - Analysis scripts for depth scaling and benchmarking

## Usage

```python
from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Qubit
from k_local_trotter import construct_trotter_step

hamiltonian_terms = [
    (QubitPauliString({Qubit(0): Pauli.Z, Qubit(1): Pauli.Z}), 1.0),
    (QubitPauliString({Qubit(2): Pauli.X}), 0.5)
]

circuit = construct_trotter_step(
    hamiltonian_terms,
    n_qubits=4,
    k=2,
    time=0.1,
    enforce_connectivity=False
)
```

## Testing

```bash
cd tests
python3 test_diagonalization.py
python3 -m pytest test_integration.py -v
```

## Documentation

- `claude.md` - Project methodology and requirements
- `docs/` - Verification and analysis documentation
