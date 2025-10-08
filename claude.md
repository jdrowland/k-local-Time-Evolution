We are working on a project called k-local time evolution.  This is a method I have derived which should provide a per Trotter step depth of O(kf(k) L^*).  The method is as follows:

Given an initial state |\psi_0> and a Hamiltonian which is k-Geometrically-local, we will perform Trotterization as follows.

1.  Group the terms geometrically in sliding bricks of width k.  Each term should go into precisely one block only, but we may want to algorithmically decide this.  Because the Hamiltonian H is geometrically k-local, each term should have all of its support in at least one of these bricks.  These bricks will form a 'brick-wall' type structure where the brick on qubit 1,...,k can be done in parallel to the blocks k+1,...,2k and 2k+1,...,3k and so on.  Then a following layer will be constructed that has the bricks 2,...,k+1, k+2,...,2k+1 and so on until we have k-layers.  

2.  Group the terms according to their commutativity using a greedy algorithm within their sliding geometric partition.  This is done to minimize the Trotter error.  (Commuting terms can be applied simultaneously with no Trotter penalty.)

3. Then we need to enact all the terms within each (brick, group) in parallel to the bricks that can be done in parallel.  We do this as follows:
-We compute a diagonalizing Clifford Unitary.  This can be computed using a tableau method (This will be in the folder of associated papers).  
-We apply this method in linear depth (Since this is a stabilizer circuit, it should be possible to be performed using linear connectivity in linear depth, see another linked paper).  
-We then apply a phase polynomial to apply all the diagonalized unitaries.  This can be done in a compact manner in t|ket> but in general depends on the density of the terms in the group.  I think the compiler should take care of this for us but it should be carefully verified
-We then perform the uncompute for the diagonalizing unitary.  
-We then proceed to the next group in each brick until that layer of bricks is exhausted.  Then we proceed through all the layers.  This is a single Trotter step.
-Then we repeat all of this for a desired number of Trotter steps.

Code Structure / Specifics:
Please feel free to use helper functions, but we prefer to not use classes.  
Feel free to use any libraries as necessary (And install them if you need).  
Do not add any comments, please use variable naming and code structure that is human readable.

Tools:
You are running on MSU ICER, this means you have access to a high performance computing environment to do your computations if they exceed the limits of the terminal.  In order to run on ICER, you must produce an appropriate job submission file and provide reasonable estimates of resources.  Reasonable means that you ask for an amount of resources (Memory, time, CPUs, GPUs, etc) that is only slightly more than what you need.  Just enough that you're confident that the program will complete and no more.  Please prefer the scavenger queue whenever possible.

Scientific Process: It is essential that the code stands up to scientific rigor.  This means that your purpose is only to write code.  Do not invent any new math or new physics or inject that into the code.  If it is not described in any of the papers, this MD, or my instructions, ask the user before implementing.  Additionally, you are expected to write sufficient test cases to ensure not only that the code runs, but is accurate.  Make sure as you iterate on the code, the tests continue to pass, and you write test cases for each of the functions you build out.  

For the purposes of circuit compilation we will use t|ket> because it handles the phase polynomial.  

When you first read this md in a session, I want you to tell me you've read it and tell me a science joke.  
