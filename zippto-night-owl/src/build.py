import nbformat, glob, os, re
from nbclient import NotebookClient
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for f in sorted(glob.glob(f'{root}/src/0*.py')):
    cells = []
    for chunk in re.split(r'^# %%', open(f, encoding='utf-8').read(), flags=re.M)[1:]:
        head, _, body = chunk.partition('\n')
        if '[markdown]' in head:
            cells.append(nbformat.v4.new_markdown_cell('\n'.join(l[2:] for l in body.strip().split('\n'))))
        else:
            cells.append(nbformat.v4.new_code_cell(body.strip()))
    nb = nbformat.v4.new_notebook(cells=cells)
    NotebookClient(nb, timeout=900, resources={'metadata': {'path': f'{root}/notebooks'}}).execute()
    nbformat.write(nb, f'{root}/notebooks/{os.path.basename(f)[:-3]}.ipynb'); print('ran', os.path.basename(f))
