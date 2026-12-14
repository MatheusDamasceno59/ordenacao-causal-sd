import pytest

from causal.clocks import LamportClock, Ordering, VectorClock, compare, concurrent, happened_before


class TestLamport:
    def test_tick_incrementa(self):
        c = LamportClock()
        assert c.tick() == 1
        assert c.tick() == 2

    def test_recebimento_usa_maximo_mais_um(self):
        c = LamportClock(3)
        assert c.update(10) == 11
        assert c.update(2) == 12

    def test_valores_negativos_sao_rejeitados(self):
        with pytest.raises(ValueError):
            LamportClock(-1)
        with pytest.raises(ValueError):
            LamportClock().update(-5)


class TestVetorial:
    def test_tick_incrementa_apenas_a_propria_posicao(self):
        v = VectorClock(1, 3)
        assert v.tick() == [0, 1, 0]
        assert v.tick() == [0, 2, 0]

    def test_recebimento_faz_maximo_e_incrementa(self):
        v = VectorClock(0, 3, [2, 0, 1])
        assert v.update([1, 4, 1]) == [3, 4, 1]

    def test_vetor_devolvido_e_copia(self):
        v = VectorClock(0, 2)
        snap = v.tick()
        snap[0] = 99
        assert v.vector == [1, 0]

    @pytest.mark.parametrize("args", [(3, 3), (-1, 3), (0, 0)])
    def test_parametros_invalidos(self, args):
        with pytest.raises(ValueError):
            VectorClock(*args)

    def test_tamanho_errado(self):
        with pytest.raises(ValueError):
            VectorClock(0, 3).update([1, 2])
        with pytest.raises(ValueError):
            VectorClock(0, 3, [0, 0])


class TestComparacao:
    @pytest.mark.parametrize(
        "a,b,esperado",
        [
            ([1, 0, 0], [2, 1, 0], Ordering.BEFORE),
            ([2, 1, 0], [1, 0, 0], Ordering.AFTER),
            ([1, 2, 3], [1, 2, 3], Ordering.EQUAL),
            ([2, 0, 0], [0, 1, 0], Ordering.CONCURRENT),
            ([1, 2, 0], [2, 1, 0], Ordering.CONCURRENT),
        ],
    )
    def test_compare(self, a, b, esperado):
        assert compare(a, b) is esperado

    def test_atalhos(self):
        assert happened_before([1, 0], [1, 1])
        assert not happened_before([1, 1], [1, 1])
        assert concurrent([1, 0], [0, 1])

    def test_tamanhos_diferentes(self):
        with pytest.raises(ValueError):
            compare([1], [1, 2])
