"""Domain errors. The API maps each one to an HTTP status in a single handler."""


class ErroDominio(Exception):
    """Base class for every expected domain failure."""


class EntradaInvalida(ErroDominio):
    """The input does not satisfy the contract. Maps to 400."""


class NaoEncontrado(ErroDominio):
    """The requested object does not exist. Maps to 404."""


class JaRevisado(ErroDominio):
    """The sampled document already has a review. Maps to 409."""


class ForaDoEscopo(ErroDominio):
    """The operation requires a sample scope the audit is not running under. Maps to 409."""


class AmostraInsuficiente(ErroDominio):
    """There are not enough sampled units to estimate the quantity. Maps to 409."""
