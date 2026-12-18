from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Money(_message.Message):
    __slots__ = ("amount_minor", "currency")
    AMOUNT_MINOR_FIELD_NUMBER: _ClassVar[int]
    CURRENCY_FIELD_NUMBER: _ClassVar[int]
    amount_minor: int
    currency: str
    def __init__(self, amount_minor: _Optional[int] = ..., currency: _Optional[str] = ...) -> None: ...

class InvoiceLine(_message.Message):
    __slots__ = ("text", "amount")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    AMOUNT_FIELD_NUMBER: _ClassVar[int]
    text: str
    amount: Money
    def __init__(self, text: _Optional[str] = ..., amount: _Optional[_Union[Money, _Mapping]] = ...) -> None: ...

class IssueInvoiceRequest(_message.Message):
    __slots__ = ("run_id", "period", "cost_centre", "lines")
    RUN_ID_FIELD_NUMBER: _ClassVar[int]
    PERIOD_FIELD_NUMBER: _ClassVar[int]
    COST_CENTRE_FIELD_NUMBER: _ClassVar[int]
    LINES_FIELD_NUMBER: _ClassVar[int]
    run_id: str
    period: str
    cost_centre: str
    lines: _containers.RepeatedCompositeFieldContainer[InvoiceLine]
    def __init__(self, run_id: _Optional[str] = ..., period: _Optional[str] = ..., cost_centre: _Optional[str] = ..., lines: _Optional[_Iterable[_Union[InvoiceLine, _Mapping]]] = ...) -> None: ...

class CategorisedLine(_message.Message):
    __slots__ = ("text", "amount", "category", "source")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    AMOUNT_FIELD_NUMBER: _ClassVar[int]
    CATEGORY_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    text: str
    amount: Money
    category: str
    source: str
    def __init__(self, text: _Optional[str] = ..., amount: _Optional[_Union[Money, _Mapping]] = ..., category: _Optional[str] = ..., source: _Optional[str] = ...) -> None: ...

class IssueInvoiceResponse(_message.Message):
    __slots__ = ("invoice_id", "total", "lines")
    INVOICE_ID_FIELD_NUMBER: _ClassVar[int]
    TOTAL_FIELD_NUMBER: _ClassVar[int]
    LINES_FIELD_NUMBER: _ClassVar[int]
    invoice_id: str
    total: Money
    lines: _containers.RepeatedCompositeFieldContainer[CategorisedLine]
    def __init__(self, invoice_id: _Optional[str] = ..., total: _Optional[_Union[Money, _Mapping]] = ..., lines: _Optional[_Iterable[_Union[CategorisedLine, _Mapping]]] = ...) -> None: ...
