import numpy as np
from typing import List, Tuple, Dict
from pytket.pauli import QubitPauliString
from pytket.circuit import Qubit
import sys
sys.path.append('..')
from algebraic_partitioning import greedy_commutator_grouping


def translation_symmetric_grouping_correct(brick_terms_dict: Dict[Tuple[int, Tuple[int, int]], List[Tuple[QubitPauliString, float]]],
                                           brick_layers: List[List[Tuple[int, int]]],
                                           d: int):
    print("="*80)
    print("TRANSLATION SYMMETRIC COMMUTATOR GROUPING (CORRECTED)")
    print("="*80)

    grouped_terms = {}

    for layer_idx, layer in enumerate(brick_layers):
        print(f"\nLayer {layer_idx}:")

        if not layer:
            continue

        representative_brick = layer[0]
        brick_key = (layer_idx, representative_brick)
        representative_terms = brick_terms_dict[brick_key]

        print(f"  Representative brick: {representative_brick}")
        print(f"  Representative has {len(representative_terms)} terms")

        representative_groups = greedy_commutator_grouping(representative_terms)
        print(f"  Greedy grouping: {len(representative_terms)} terms → {len(representative_groups)} groups")

        for brick in layer:
            brick_key = (layer_idx, brick)
            brick_terms = brick_terms_dict[brick_key]

            if not brick_terms:
                grouped_terms[brick_key] = []
                continue

            brick_offset = brick[0] - representative_brick[0]

            brick_term_to_group = {}
            for group_idx, group in enumerate(representative_groups):
                for term, coeff in group:
                    shifted_term_dict = {}
                    for qubit, pauli in term.to_dict().items():
                        shifted_qubit = Qubit(qubit.index[0] + brick_offset)
                        shifted_term_dict[shifted_qubit] = pauli

                    shifted_term = QubitPauliString(shifted_term_dict)
                    brick_term_to_group[shifted_term] = group_idx

            brick_groups = [[] for _ in range(len(representative_groups))]

            assigned_count = 0
            for term, coeff in brick_terms:
                found = False
                for shifted_term, group_idx in brick_term_to_group.items():
                    if term.to_dict() == shifted_term.to_dict():
                        brick_groups[group_idx].append((term, coeff))
                        assigned_count += 1
                        found = True
                        break

                if not found:
                    brick_groups.append([(term, coeff)])
                    assigned_count += 1

            brick_groups = [g for g in brick_groups if g]

            grouped_terms[brick_key] = brick_groups

            if brick == representative_brick:
                print(f"    Representative: {len(brick_terms)} terms → {len(brick_groups)} groups")
            else:
                print(f"    Brick {brick}: {len(brick_terms)} terms → {len(brick_groups)} groups, {assigned_count} assigned")

    total_terms_original = sum(len(terms) for terms in brick_terms_dict.values())
    total_terms_grouped = sum(sum(len(group) for group in groups)
                             for groups in grouped_terms.values())

    print(f"\n{'='*80}")
    print(f"Total terms: original={total_terms_original}, grouped={total_terms_grouped}")

    if total_terms_original == total_terms_grouped:
        print("✓ No terms lost!")
    else:
        print(f"⚠ Lost {total_terms_original - total_terms_grouped} terms!")

    return grouped_terms
