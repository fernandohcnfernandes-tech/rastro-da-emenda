"""Regras de alerta A1–A9 (indícios para apuração). Funções puras sobre `DadosEmenda`."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from rastro.motor.contabil import ExecucaoContabil
from rastro.motor.ia import CONFIANCA_MINIMA

PRAZO_PADRAO_DIAS = 180
CONFIANCA_REVISAO = 0.45
FAIXA_A7 = (0.5, 1.5)
MINIMO_CAPITAL = Decimal("0.70")
SITUACOES_RELATORIO_OK = {"DISPONIBILIZADO", "ENVIADO", "ENVIADO_PARA_ANALISE", "CONCLUIDO", "APROVADO", "ANALISADO"}
EXECUCAO_DECLARADA_MINIMA = Decimal("0.70")  # relatório entregue que declara ≥ 70% do repassado como executado
EXECUCAO_CONTABIL_MINIMA = Decimal("0.70")  # ente empenhou ≥ 70% das emendas Pix recebidas há mais de 180 dias
SEM_EMPENHO_MAXIMO = Decimal("0.30")  # ente empenhou < 30%: recursos parados sem empenho (A9)
TIPOS_CONTRATO = {"contrato", "extrato_contrato"}
TIPOS_DIRETOS = {"dispensa", "inexigibilidade"}


@dataclass
class Correspondencia:
    """Evidência avaliada para a emenda (pela IA ou heurística)."""

    id_evidencia: int
    fonte: str
    tipo_ato: str | None
    modalidade: str | None
    valor: Decimal | None
    compativel: bool
    confianca: float
    url: str | None = None
    objeto: str | None = None
    justificativa: str | None = None

    @property
    def conta(self) -> bool:
        """Só conta como evidência quando compatível com confiança ≥ 0,6."""
        return self.compativel and self.confianca >= CONFIANCA_MINIMA

    @property
    def em_revisao(self) -> bool:
        """Possivelmente compatível, mas com confiança insuficiente: não conta como evidência nem como ausência."""
        return self.compativel and CONFIANCA_REVISAO <= self.confianca < CONFIANCA_MINIMA

    @property
    def eh_contrato(self) -> bool:
        return self.fonte in {"pncp_contrato", "tce_contrato"} or (self.tipo_ato or "") in TIPOS_CONTRATO

    @property
    def eh_contratacao_direta(self) -> bool:
        tipo = (self.tipo_ato or "").lower()
        modalidade = (self.modalidade or "").lower()
        return tipo in TIPOS_DIRETOS or "dispensa" in modalidade or "inexigib" in modalidade


@dataclass(frozen=True)
class Relatorio:
    """Relatório de gestão do Transferegov: declaração do próprio ente, não documento independente."""

    tipo: str | None
    situacao: str | None
    valor_executado: Decimal | None = None
    valor_pendente: Decimal | None = None

    @property
    def entregue(self) -> bool:
        return (self.situacao or "").upper() in SITUACOES_RELATORIO_OK

    @property
    def final(self) -> bool:
        return self.entregue and (self.tipo or "").lower() == "final"


@dataclass
class DadosEmenda:
    id_plano_acao: int
    hoje: date
    valor_custeio: Decimal | None = None
    valor_investimento: Decimal | None = None
    valor_repassado: Decimal | None = None
    primeiro_pagamento: date | None = None
    codigo_ibge: str | None = None
    esfera: str | None = None
    populacao: int | None = None
    obrigado_pncp: bool | None = None
    coberto_querido_diario: bool = False
    coberto_tce: str | None = None  # sigla do Tribunal de Contas com dados abertos de contratos (ex.: TCE-RS)
    tem_registro_pncp: bool = False
    pncp_verificado: bool = True  # False enquanto a carga do PNCP não consultou nenhum CNPJ da emenda
    objeto: str | None = None
    plano_generico: bool | None = None
    relatorios: list[Relatorio] = field(default_factory=list)  # aceita também tuplas (tipo, situação, ...)
    correspondencias: list[Correspondencia] = field(default_factory=list)
    contabil: ExecucaoContabil | None = None  # MSC do SICONFI (fonte 706), agregada por ente
    prazo_dias: int = PRAZO_PADRAO_DIAS
    limite_populacao: int = 20_000

    def __post_init__(self) -> None:
        self.relatorios = [r if isinstance(r, Relatorio) else Relatorio(*r) for r in self.relatorios]

    def _maior_executado(self, somente_final: bool) -> Decimal | None:
        valores = [
            r.valor_executado
            for r in self.relatorios
            if r.entregue and (r.final or not somente_final) and r.valor_executado is not None
        ]
        return max(valores) if valores else None

    def _fracao(self, valor: Decimal | None) -> Decimal | None:
        if valor is None or not self.valor_repassado:
            return None
        return valor / self.valor_repassado

    @property
    def execucao_declarada(self) -> Decimal | None:
        """Maior valor executado declarado num relatório de gestão entregue, final ou parcial (None se não houver)."""
        return self._maior_executado(somente_final=False)

    @property
    def fracao_declarada(self) -> Decimal | None:
        return self._fracao(self.execucao_declarada)

    @property
    def fracao_final_declarada(self) -> Decimal | None:
        """Fração declarada no relatório de gestão final entregue (base do alerta A8)."""
        return self._fracao(self._maior_executado(somente_final=True))

    @property
    def execucao_declarada_suficiente(self) -> bool:
        """Relatório entregue (final ou parcial) declarando ≥ 70% do repassado como executado."""
        return self.fracao_declarada is not None and self.fracao_declarada >= EXECUCAO_DECLARADA_MINIMA

    @property
    def contabil_aplicavel(self) -> bool:
        """A matriz contábil do ente só julga emendas pagas há mais de 180 dias antes da referência."""
        c = self.contabil
        return bool(
            c
            and c.usa_fonte
            and c.fracao_empenhada is not None
            and self.primeiro_pagamento is not None
            and self.primeiro_pagamento <= c.corte
        )

    @property
    def execucao_contabil(self) -> bool:
        """O ente empenhou ≥ 70% das emendas Pix recebidas há mais de 180 dias (declaração contábil agregada)."""
        return self.contabil_aplicavel and self.contabil.fracao_empenhada >= EXECUCAO_CONTABIL_MINIMA

    @property
    def recursos_sem_empenho(self) -> bool:
        """O ente empenhou < 30% das emendas Pix recebidas há mais de 180 dias, mesmo somando o pré-empenho."""
        return self.contabil_aplicavel and self.contabil.fracao_comprometida < SEM_EMPENHO_MAXIMO

    @property
    def empenho_em_andamento(self) -> bool:
        """Empenhado < 30%, mas o pré-empenho (licitação ou contrato em curso) leva o comprometido a ≥ 30%."""
        return (
            self.contabil_aplicavel
            and self.contabil.fracao_empenhada < SEM_EMPENHO_MAXIMO
            and self.contabil.fracao_comprometida >= SEM_EMPENHO_MAXIMO
        )

    @property
    def dias_desde_pagamento(self) -> int | None:
        return (self.hoje - self.primeiro_pagamento).days if self.primeiro_pagamento else None

    @property
    def municipio_pequeno(self) -> bool:
        return self.esfera == "municipal" and self.populacao is not None and self.populacao <= self.limite_populacao

    @property
    def fontes_que_cobrem(self) -> list[str]:
        """Fontes capazes de mostrar a execução neste ente."""
        fontes = []
        if self.obrigado_pncp or self.tem_registro_pncp or not self.municipio_pequeno:
            fontes.append("PNCP")
        if self.coberto_querido_diario:
            fontes.append("Querido Diário")
        if self.coberto_tce:
            fontes.append(self.coberto_tce)
        return fontes

    @property
    def evidencias_validas(self) -> list[Correspondencia]:
        return [c for c in self.correspondencias if c.conta]

    @property
    def em_revisao(self) -> list[Correspondencia]:
        return [c for c in self.correspondencias if c.em_revisao]


def a1_pago_sem_evidencia(d: DadosEmenda) -> bool:
    dias = d.dias_desde_pagamento
    return (
        dias is not None
        and dias > d.prazo_dias
        and d.pncp_verificado
        and bool(d.fontes_que_cobrem)
        and not d.evidencias_validas
        and not d.em_revisao
    )


def a2_plano_generico(d: DadosEmenda) -> bool:
    return bool(d.plano_generico)


def a3_relatorio_ausente(d: DadosEmenda) -> bool:
    dias = d.dias_desde_pagamento
    if dias is None or dias <= d.prazo_dias:
        return False
    return not any(r.entregue for r in d.relatorios)


def a4_capital_abaixo_de_70(d: DadosEmenda) -> bool:
    custeio = d.valor_custeio or Decimal(0)
    investimento = d.valor_investimento or Decimal(0)
    total = custeio + investimento
    return total > 0 and investimento / total < MINIMO_CAPITAL


def a5_objeto_divergente(d: DadosEmenda) -> bool:
    """Contrato do mesmo ente, na janela e na faixa de valor, julgado incompatível — e nenhum compatível."""
    if d.evidencias_validas:
        return False
    return any(c.eh_contrato and not c.compativel and c.confianca >= CONFIANCA_MINIMA for c in d.correspondencias)


def a6_contratacao_direta(d: DadosEmenda) -> bool:
    return any(c.eh_contratacao_direta for c in d.evidencias_validas)


def valor_contratado(contratos: list[Correspondencia]) -> Decimal:
    """Soma os contratos sem contar duas vezes o mesmo contrato publicado em duas fontes (PNCP e Tribunal de Contas).

    Valores iguais vindos de fontes diferentes são tratados como o mesmo contrato; dentro de uma fonte, contratos
    de mesmo valor continuam distintos. Para cada valor, vale a fonte que tem mais contratos com ele.
    """
    por_valor: dict[Decimal, dict[str, int]] = {}
    for c in contratos:
        if c.valor:
            fontes = por_valor.setdefault(c.valor, {})
            fontes[c.fonte] = fontes.get(c.fonte, 0) + 1
    return sum((valor * max(fontes.values()) for valor, fontes in por_valor.items()), Decimal(0))


def a7_valor_desproporcional(d: DadosEmenda, faixa: tuple[float, float] = FAIXA_A7) -> bool:
    if not d.valor_repassado:
        return False
    contratos = [c for c in d.evidencias_validas if c.eh_contrato and c.valor]
    if not contratos:
        return False
    razao = float(valor_contratado(contratos) / d.valor_repassado)
    return not (faixa[0] <= razao <= faixa[1])


def a8_execucao_declarada_baixa(d: DadosEmenda) -> bool:
    """Relatório final entregue declara menos de 70% do repassado como executado."""
    return d.fracao_final_declarada is not None and d.fracao_final_declarada < EXECUCAO_DECLARADA_MINIMA


def a9_recursos_sem_empenho(d: DadosEmenda) -> bool:
    """SICONFI: menos de 30% das emendas Pix recebidas há mais de 180 dias empenhadas ou pré-empenhadas."""
    return d.recursos_sem_empenho and not d.evidencias_validas


REGRAS = {
    "A1": a1_pago_sem_evidencia,
    "A2": a2_plano_generico,
    "A3": a3_relatorio_ausente,
    "A4": a4_capital_abaixo_de_70,
    "A5": a5_objeto_divergente,
    "A6": a6_contratacao_direta,
    "A7": a7_valor_desproporcional,
    "A8": a8_execucao_declarada_baixa,
    "A9": a9_recursos_sem_empenho,
}

DESCRICAO = {
    "A1": "Pago há mais que o prazo de referência sem contratação ou contrato nas fontes que cobrem o ente",
    "A2": "Plano de trabalho genérico, que dificulta verificar a execução",
    "A3": "Relatório de gestão ausente ou pendente",
    "A4": "Menos de 70% do valor em despesas de capital (art. 166-A da Constituição)",
    "A5": "Contrato do ente no período com objeto diferente do objeto da emenda",
    "A6": "Contratação direta (dispensa ou inexigibilidade) associada ao recurso",
    "A7": "Valor contratado muito acima ou abaixo do valor repassado",
    "A8": "Relatório de gestão final declara menos de 70% do valor repassado como executado",
    "A9": "Contabilidade do ente (SICONFI): menos de 30% das emendas Pix recebidas há mais de 180 dias empenhadas"
    " ou pré-empenhadas",
}


def aplicar_regras(d: DadosEmenda) -> list[str]:
    return [codigo for codigo, regra in REGRAS.items() if regra(d)]
