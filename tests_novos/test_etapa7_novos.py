import datetime
from unittest.mock import call

import pytest

from arrow import parser, util
from arrow.constants import (
    MAX_ORDINAL,
    MAX_TIMESTAMP,
    MAX_TIMESTAMP_MS,
    MAX_TIMESTAMP_US,
    MIN_ORDINAL,
)


class TestParseMultiformatReforcado:
    """Corrige o defeito de mock da Etapa 5 e reforça bordas de _parse_multiformat."""

    def test_parse_multiformat_fallback_real_com_mock(self, mocker):
        """Substitui o patch sobrescrito de test_parser.py:24 por side_effect sequencial."""
        dt_parser = parser.DateTimeParser()
        esperado = datetime.datetime(2026, 12, 8)
        mock_parse = mocker.patch.object(
            dt_parser,
            "parse",
            side_effect=[parser.ParserMatchError("sem casamento"), esperado],
        )

        resultado = dt_parser._parse_multiformat("2026-12-08", ["DD/MM/YYYY", "YYYY-MM-DD"])

        assert resultado == esperado
        assert mock_parse.call_count == 2
        assert mock_parse.call_args_list == [
            call("2026-12-08", "DD/MM/YYYY"),
            call("2026-12-08", "YYYY-MM-DD"),
        ]

    def test_parse_multiformat_para_no_primeiro_formato_valido(self, mocker):
        """Garante que o laço interrompe (break) assim que um formato casa."""
        dt_parser = parser.DateTimeParser()
        esperado = datetime.datetime(2026, 12, 8)
        mock_parse = mocker.patch.object(
            dt_parser,
            "parse",
            side_effect=[esperado, RuntimeError("não deveria testar formato seguinte")],
        )

        resultado = dt_parser._parse_multiformat("2026-12-08", ["YYYY-MM-DD", "DD/MM/YYYY"])

        assert resultado == esperado
        assert mock_parse.call_count == 1

    def test_parse_multiformat_integracao_real_sem_mock(self):
        """Valida fallback real entre formatos sem dublês."""
        dt_parser = parser.DateTimeParser()
        resultado = dt_parser._parse_multiformat("08/12/2026", ["YYYY-MM-DD", "DD/MM/YYYY"])
        assert resultado == datetime.datetime(2026, 12, 8)

    def test_parse_multiformat_lista_vazia_lanca_parser_error(self):
        dt_parser = parser.DateTimeParser()
        with pytest.raises(parser.ParserError):
            dt_parser._parse_multiformat("2026-12-08", [])

    def test_parse_multiformat_propaga_excecao_inesperada(self, mocker):
        dt_parser = parser.DateTimeParser()
        mocker.patch.object(dt_parser, "parse", side_effect=RuntimeError("erro inesperado"))
        with pytest.raises(RuntimeError, match="erro inesperado"):
            dt_parser._parse_multiformat("2026-12-08", ["YYYY-MM-DD"])


class TestUtilValoresLimite:
    """Testes de Análise de Valor-Limite (BVA) em arrow/util.py para matar mutantes sobreviventes."""

    @pytest.mark.parametrize(
        "weekday, data_esperada",
        [
            (0, datetime.date(2026, 12, 14)),  # limite inferior exato (segunda)
            (6, datetime.date(2026, 12, 13)),  # limite superior exato (domingo)
        ],
    )
    def test_next_weekday_limites_exatos(self, weekday, data_esperada):
        base = datetime.date(2026, 12, 8)  # terça-feira
        assert util.next_weekday(base, weekday).date() == data_esperada

    @pytest.mark.parametrize("weekday_invalido", [-1, 7])
    def test_next_weekday_fora_dos_limites(self, weekday_invalido):
        with pytest.raises(ValueError):
            util.next_weekday(datetime.date(2026, 12, 8), weekday_invalido)

    @pytest.mark.parametrize("valor_valido", [MIN_ORDINAL, MAX_ORDINAL])
    def test_validate_ordinal_limites_exatos(self, valor_valido):
        util.validate_ordinal(valor_valido)

    @pytest.mark.parametrize("valor_bool", [True, False])
    def test_validate_ordinal_rejeita_booleanos(self, valor_bool):
        with pytest.raises(TypeError):
            util.validate_ordinal(valor_bool)

    @pytest.mark.parametrize("valor_invalido", [MIN_ORDINAL - 1, MAX_ORDINAL + 1])
    def test_validate_ordinal_fora_dos_limites(self, valor_invalido):
        with pytest.raises(ValueError):
            util.validate_ordinal(valor_invalido)

    def test_normalize_timestamp_limites_exatos(self):
        # Exatamente MAX_TIMESTAMP não deve ser dividido por 1000
        assert util.normalize_timestamp(MAX_TIMESTAMP) == MAX_TIMESTAMP
        # Exatamente MAX_TIMESTAMP_MS cai no ramo de microssegundos (/ 1_000_000)
        assert util.normalize_timestamp(MAX_TIMESTAMP_MS) == MAX_TIMESTAMP_MS / 1_000_000
        # Exatamente MAX_TIMESTAMP_US estoura o limite superior e deve lançar ValueError
        with pytest.raises(ValueError):
            util.normalize_timestamp(MAX_TIMESTAMP_US)

    @pytest.mark.parametrize(
        "ano, semana, dia, esperado",
        [
            (2020, 1, 1, datetime.date(2019, 12, 30)),  # limites inferiores exatos (1, 1)
            (2020, 53, 7, datetime.date(2021, 1, 3)),   # limites superiores exatos (53, 7)
        ],
    )
    def test_iso_to_gregorian_limites_exatos(self, ano, semana, dia, esperado):
        assert util.iso_to_gregorian(ano, semana, dia) == esperado

    @pytest.mark.parametrize("semana, dia", [(0, 1), (54, 1), (1, 0), (1, 8)])
    def test_iso_to_gregorian_fora_dos_limites(self, semana, dia):
        with pytest.raises(ValueError):
            util.iso_to_gregorian(2020, semana, dia)

    @pytest.mark.parametrize("bound", ["()", "(]", "[)", "[]"])
    def test_validate_bounds_todos_validos(self, bound):
        util.validate_bounds(bound)

    @pytest.mark.parametrize("bound_invalido", ["", "(", "{}", "[["])
    def test_validate_bounds_invalidos(self, bound_invalido):
        with pytest.raises(ValueError):
            util.validate_bounds(bound_invalido)