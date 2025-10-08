import numpy as np
import sys
sys.path.append('..')

from pytket.pauli import Pauli, QubitPauliString
from pytket.circuit import Circuit, Qubit, OpType
from translation_symmetric_compilation import build_brick, tile_layer
from optimized_bh.correct_depth_analysis import get_two_qubit_depth


def test_simple_brick_tiling():
    print("="*80)
    print("SIMPLE BRICK TILING TEST: Verify constant depth scaling")
    print("="*80)

    k = 4

    pauli_block = [
        QubitPauliString({Qubit(0): Pauli.X, Qubit(1): Pauli.X}),
        QubitPauliString({Qubit(1): Pauli.Z, Qubit(2): Pauli.Z}),
        QubitPauliString({Qubit(0): Pauli.Y, Qubit(2): Pauli.Y}),
        QubitPauliString({Qubit(0): Pauli.Z, Qubit(1): Pauli.Z, Qubit(2): Pauli.Z}),
    ]
    angles = [0.1, 0.2, 0.15, 0.3]

    brick = build_brick(pauli_block, angles, k)

    print(f"\nBrick circuit (k={k}):")
    print(f"  Depth: {brick.depth()}")
    print(f"  2q gates: {brick.n_gates_of_type(OpType.CX)}")

    print(f"\n{'N':<6} {'2q-Depth':<10} {'Depth/N':<12}")
    print("-" * 40)

    for N in [8, 12, 16, 20, 24, 32, 40]:
        circuit = tile_layer(N, brick, k, offset=0)

        depth = get_two_qubit_depth(circuit, N)
        depth_per_qubit = depth / N

        print(f"{N:<6} {depth:<10} {depth_per_qubit:<12.3f}")

    print(f"\nIf tiling is working correctly, depth should be constant (not scale with N)")


if __name__ == "__main__":
    test_simple_brick_tiling()
