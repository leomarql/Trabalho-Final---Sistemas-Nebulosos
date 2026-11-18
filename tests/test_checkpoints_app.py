"""Os checkpoints que o app roda na página Validação da IA passam."""
from tutor_fuzzy.checkpoints import CHECKPOINTS, rodar


def test_todos_os_checkpoints_do_app_passam():
    res = rodar()
    assert len(res) == len(CHECKPOINTS) >= 8
    assert all(r.ok for r in res), [(r.checkpoint.nome, r.obtido) for r in res if not r.ok]
