# Shape read of Rosetta-Shape-Core and the repos wired to it, 2026-12-29

Status: PROPOSED. Written before any graph was built or embedded.

Read-only on every repo. The owner's descriptions are the owner's. No cultural glyph is described, drawn, named or interpreted here.

## 1. Written first: what I expect, and what would show there is nothing

Seen before writing this: the spec files, the fields of the 18 bridge files, `.fieldlink.json` in each repo, and the four files that state the 8-state encoding. No graph count, eigenvalue, cluster or control had been computed.
So these are not predictions, because I had already read them: the 8-state labels disagree between files; `explorative-math` names Rosetta nowhere outside an archived return; several links run one way only.

Graphs
- A, ontology: shapes, families F01-F20, principles P01-P12; edges are the links those records state.
- B, wiring: A plus bridges, the mapped items inside them (encoders and others), repos, files that name a Rosetta id, and other linked ids. An item links to the ids in its own record. Two ids in one record are not linked to each other, so no triangle is made by the counting rule.

Embedding: eigenvectors 2-4 (3D) and 2-5 (4D) of the symmetric normalised graph Laplacian, on the largest connected component.

Measures
- T1: sum of eigenvalues 2 to 4. Lower means stronger low-dimensional structure.
- T2: number of triangles.
- T3: Betti numbers b1 and b2 of the clique complex (graph A).
- T4: gap between eigenvalues 5 and 4 of the 4D cut (is a fourth axis the natural stopping place?), counting the zero eigenvalue as number 1: eigenvalue 6 minus eigenvalue 5.

Controls, 500 random graphs each
- N1: same degrees (double edge swaps).
- N2: same degrees and the same number of edges between each pair of node types. This asks whether anything is left once "families link to shapes, items link to families" is given away for free.

Expectations
- E1: B beats N1 on T1 and T2. On N2 I expect less, perhaps nothing.
- E2: in A the hubs are the icosahedron and the dodecahedron, because each record of a family or principle points at one of them. That would be a filing rule, not a discovery.
- E3: among repos the shape is close to a star around Rosetta-Shape-Core; taking it out splits the rest into at least three pieces.
- E4: the fourth axis is not special. T4 sits inside the control range.
- E5: no cluster lines up one-to-one with the five solids.

FALSIFIER: if T1 and T2 both sit inside the middle 95% of N1, on both graphs, there is no structure here beyond what a random graph with the same degrees gives, and section 3 must say so.
WEAKER FALSIFIER: if they beat N1 but not N2, the structure is only the filing scheme (which kinds of record may link to which), and must be reported as that.
