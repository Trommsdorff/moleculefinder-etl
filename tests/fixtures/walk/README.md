# The reader walk's fixture pages (tests/test_review_walk.py)

Served by a local server in the test at the address the file names (`m_drawn.html` is `/m/drawn`, `index.html` is
`/`). One page per check of `moleculefinder_etl/review/walk.py`, each carrying the problem that check must find, and
`clean.html`, which must give no finding. `block.html` sends the site's events and loads the analytics the way the live
site does; the server counts every request it receives, and none of those may reach it.
