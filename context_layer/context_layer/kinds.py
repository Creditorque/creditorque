"""The entity types the extraction sorts entities into (design 09, section 3).

Graphiti hands each model's docstring to the model as the type's definition and stores the
type's name as one more label on the entity, beside `Entity`. An entity that fits none keeps
`Entity` alone. Five types, because they are what a credit reader tells apart in a news item:
who borrows, what is borrowed, who rates it, who lends, invests or advises, and who runs it.
The page colours entities by these labels.
"""

from pydantic import BaseModel


class Company(BaseModel):
    """An operating company: an issuer or borrower, its customer, supplier or competitor, or a
    subsidiary. Not a bank, fund, rating agency, adviser or law firm."""


class DebtInstrument(BaseModel):
    """A specific debt or security: a bond, note, term loan, credit facility, revolver, or a
    named issue such as '8.75% senior notes due 2033'."""


class RatingAgency(BaseModel):
    """A credit rating agency that assigns or changes ratings and outlooks."""


class FinancialFirm(BaseModel):
    """A bank, lender, arranger, private equity firm, fund, investor or noteholder group, or a
    financial, restructuring or legal adviser."""


class Person(BaseModel):
    """A named person, such as an executive, director, analyst or investor."""


ENTITY_TYPES: dict[str, type[BaseModel]] = {
    m.__name__: m for m in (Company, DebtInstrument, RatingAgency, FinancialFirm, Person)
}
