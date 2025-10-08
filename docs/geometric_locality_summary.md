# Geometric Locality Enforcement

## Problem

The initial implementation violated geometric locality by using long-range CX gates:
- `CX(0, 5)` - distance 5
- `CX(2, 7)` - distance 5

This defeats the purpose of k-local compilation, which assumes linear/nearest-neighbor connectivity.

## Solution

Integrated pytket's routing system to enforce linear connectivity:

```python
from pytket.routing import Architecture
from pytket.device import Device
from pytket.passes import DefaultMappingPass

# Define linear architecture
linear_arch = Architecture([(i, i+1) for i in range(n_qubits - 1)])
device = Device({}, {}, linear_arch)

# Apply routing pass
routing_pass = DefaultMappingPass(device)
routing_pass.apply(circuit)
```

## Results

### Simple Test Case
- Hamiltonian: `XX` on qubits (0,5) and `YY` on qubits (2,7)
- **Before routing**: 4 CX gates with distances up to 5
- **After routing**: All CX gates are nearest-neighbor ✓

### Realistic Bose-Hubbard (Unary Encoding)
- System: `Lx=10, U=10, d=4, unary encoding`
- **40 qubits**
- **668 Hamiltonian terms**
- **Max locality k=8** (geometric span)
- Locality distribution: {1: 20, 4: 72, 5: 144, 6: 216, 7: 144, 8: 72}

Circuit stats:
- Total gates: 12,710
- CX gates: 1,849
- **All CX gates respect linear connectivity** ✓

## Implementation

Modified `trotter_step.py` to include optional routing:

```python
def construct_trotter_step(hamiltonian_terms, n_qubits, k, time,
                           enforce_connectivity=True):
    # ... build circuit ...

    if enforce_connectivity:
        linear_arch = Architecture([(i, i+1) for i in range(n_qubits - 1)])
        device = Device({}, {}, linear_arch)
        routing_pass = DefaultMappingPass(device)
        routing_pass.apply(circuit)

    return circuit
```

## Key Insight

The depth scaling with k remains valid **only when geometric locality is enforced**. Pytket handles the routing transparently, inserting SWAP networks as needed to bring distant qubits together while maintaining the brick-wall structure.
