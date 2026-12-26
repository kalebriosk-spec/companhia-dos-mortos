"""Cenários determinísticos; nenhum sorteio de mesa."""
import unittest
from mesa import ataque, base, disputa, impacto, pagar, perda_san, proxima, reacao


class MesaTests(unittest.TestCase):
    def test_troca_historica(self):
        self.assertEqual(disputa((15, 5), 16), "sucesso")
        self.assertEqual(impacto(24, 6).pv, 18)
        r = ataque((18, 5), 16, "1d8 + 2", [7], pv=18)
        self.assertEqual((r.premio, r.impacto.liquido, r.impacto.pv), (2, 11, 7))
        r = ataque(None, None, "1d8 + 2", [6], pv=7)
        self.assertEqual((r.premio, r.impacto.liquido, r.impacto.pv), (0, 8, 0))
        self.assertEqual(perda_san((11, 1), 16), 4)

    def test_disputas_todas_as_faces(self):
        for a in range(1, 21):
            for b in range(1, 21):
                esperado = "dupla falha" if a == b == 1 else "empate" if a == b else "sucesso" if a > b else "falha"
                self.assertEqual(disputa((a, 0), (b, 0)), esperado)
        self.assertEqual(disputa((20, -8), (19, 8)), "sucesso")
        self.assertEqual(disputa((1, 8), (2, -8)), "falha")
        self.assertEqual(disputa((20, 2), (20, 3)), "falha")

    def test_premios(self):
        for autor, esperado in [((10, 5), 0), ((11, 5), 2), ((20, 5), 3)]:
            r = ataque(autor, 11, "1d6", [2], pv=12)
            self.assertEqual(r.premio, esperado)
        r = ataque((20, 5), 11, "1d6", [2], pv=12, efeito=True)
        self.assertEqual((r.premio, r.efeito_excepcional), (0, True))
        self.assertIsNone(ataque((1, 5), 11, "1d6", [], pv=12).impacto)

    def test_empate(self):
        for pe, saldo, resposta in [(4, 2, 0), (1, 1, 1), (None, None, 1)]:
            r = ataque((11, 2), 13, "1d4", [1], pv=10, pe=pe)
            self.assertEqual((r.pe_apos_empate, r.resposta_adversaria, r.impacto.pv), (saldo, resposta, 9))

    def test_protecao_e_limites(self):
        self.assertEqual(impacto(10, 2, 3).liquido, 0)
        self.assertEqual(impacto(10, 2, 3, interno=True).liquido, 2)
        self.assertTrue(impacto(20, 10).incapacitado)
        self.assertFalse(impacto(20, 10, estrutura=True).incapacitado)
        self.assertTrue(impacto(4, 7, estrutura=True).incapacitado)
        for dano, grau in [(0, "nenhuma"), (1, "leve"), (4, "séria"), (7, "grave"), (10, "crítica")]:
            self.assertEqual(impacto(20, dano).lesao, grau)
        with self.assertRaises(ValueError):
            impacto(10, 2, 4)

    def test_recursos(self):
        self.assertEqual(pagar(4, 4), 0)
        self.assertEqual(reacao(4, 0), 4)
        self.assertEqual(reacao(4, 1, 1), 1)
        self.assertIsNone(reacao(None, 0))
        for saldo, custo in [(None, 1), (1, 2), (3, -1)]:
            with self.assertRaises(ValueError):
                pagar(saldo, custo)
        for pe, usadas in [(1, 1), (9, 2)]:
            with self.assertRaises(ValueError):
                reacao(pe, usadas)
        self.assertEqual(proxima(2, 1), 4)
        self.assertEqual(proxima(2, 0), 3)

    def test_dados_e_san(self):
        self.assertEqual(base("2d8 + 1", [8, 3]), 12)
        for perfil, dados in [("2d8", [1]), ("1d6", [7]), ("1d4", [0]), ("x", [])]:
            with self.assertRaises(ValueError):
                base(perfil, dados)
        for cd, perda in [(12, 2), (16, 4), (20, 6)]:
            self.assertEqual(perda_san((1, 0), cd), perda)
            self.assertEqual(perda_san((20, 0), cd), 0)
            self.assertEqual(perda_san((cd if cd < 20 else 19, 0 if cd < 20 else 1), cd), 1)


if __name__ == "__main__":
    unittest.main()
