from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class Matter(BaseModel):
    """Represents a specific legal case or 'matter' from the submission."""
    title: str = Field(description="The formal name of the legal matter or case.")
    client: str = Field(description="The name of the client involved.")
    summary: str = Field(description="A brief description of the work performed.")
    significance: str = Field(description="Why this matter is strategically important.")
    lead_partner: str = Field(description="The primary partner in charge of this matter.")
    is_cross_border: bool = Field(description="True if the matter involves multiple jurisdictions.")
    cross_border_jurisdictions: Optional[str] = Field(default="", description="If cross-border, list the jurisdictions involved (e.g. 'USA, Mexico, Chile').")
    team_members: Optional[str] = Field(default="", description="Other team members who worked on this matter.")
    other_firms: Optional[str] = Field(default="", description="Other law firms advising on the matter and their roles.")
    matter_value: Optional[str] = Field(default="", description="The monetary value of the deal/matter with currency (e.g. 'USD 250 million').")
    value_conflict: Optional[str] = Field(default="", description="Describe conflicting values/currencies with both alternatives and sources. Leave matter_value empty until resolved; never silently discard a conflict.")
    completion_date: Optional[str] = Field(default="", description="Date of completion or current status of the matter.")
    is_confidential: bool = Field(default=False, description="True if this matter contains confidential information not for publication.")
    is_new_client: bool = Field(default=False, description="True if the client is new within the last 12 months.")
    # v10.0: Explicit publish status — DETERMINISTIC and IMMUTABLE
    publish_status: Literal["publishable", "non_publishable", "confidential", "confirmation_required"] = Field(
        default="confirmation_required",
        description="Absent or ambiguous permissions must be confirmation_required. IMMUTABLE publish status extracted from source document. 'non_publishable' = matter appears in non-publishable/confidential section. 'confidential' = explicitly marked confidential. 'publishable' = safe for publication. The AI CANNOT change this after extraction."
    )
    source_label: Optional[str] = Field(
        default="",
        description="Exact source label, e.g. 'Publishable Matter 3' or 'Confidential Matter 2'.",
    )
    source_excerpt: Optional[str] = Field(
        default="",
        description="Verbatim source excerpt supporting this matter. Never paraphrased or expanded.",
    )
    client_role: Optional[Literal["buyer", "seller", "target", "investor", "borrower", "lender", "other"]] = Field(
        default=None,
        description="Client's transaction role only when explicit or semantically unambiguous in the source.",
    )
    counterparty: Optional[str] = Field(default="", description="Named counterparty, if stated in the source.")

class LawyerProfile(BaseModel):
    """Profile of a ranked or unranked lawyer in the practice area."""
    name: str = Field(description="Full name of the lawyer.")
    url: Optional[str] = Field(default="", description="URL to the lawyer's biography page.")
    current_ranking: Optional[str] = Field(default=None, description="Current Chambers ranking copied from source. Null when unreadable or absent; never default to Not Ranked.")
    suggested_ranking: Optional[str] = Field(default="", description="Suggested ranking for this submission cycle.")
    key_focus: Optional[str] = Field(default="", description="Key areas of focus for this lawyer.")
    bio: Optional[str] = Field(default="", description="Brief biographical paragraph about the lawyer's practice.")
    standout_work: Optional[str] = Field(default="", description="Description of standout recent work. Prefix confidential parts with [CONFIDENTIAL].")
    is_partner: Optional[bool] = Field(default=None, description="True if the lawyer is a partner.")
    is_ranked: Optional[bool] = Field(default=None, description="True if the lawyer is currently ranked.")

class ContactPerson(BaseModel):
    """A contact person for interview arrangements."""
    name: str = Field(description="Full name of the contact.")
    email: Optional[str] = Field(default="", description="Email address.")
    phone: Optional[str] = Field(default="", description="Phone number with country code.")

class HireDeparture(BaseModel):
    """A hire or departure record for the department."""
    name: str = Field(description="Name of the person who joined or departed.")
    status: str = Field(default="", description="'Joined' or 'Departed'.")
    firm: Optional[str] = Field(default="", description="Name of the firm they joined from or departed to.")

class DepartmentInfo(BaseModel):
    """Department-level information for the submission."""
    department_name: Optional[str] = Field(default="", description="Department name as used by the firm.")
    num_partners: Optional[int] = Field(default=None, description="Explicit number of partners in this department, never firm-wide totals or a count inferred from biographies. Null when unknown.")
    num_lawyers: Optional[int] = Field(default=None, description="Explicit number of other qualified lawyers in this department. Null when unknown, zero only when explicitly stated.")
    department_heads: List[ContactPerson] = Field(default_factory=list, description="Explicitly identified department heads only. A partner is not necessarily a head.")
    hires_departures: List[HireDeparture] = Field(default_factory=list, description="Partner hires and departures in last 12 months.")
    department_description: Optional[str] = Field(default="", description="What the department is best known for (B7 section).")

class FirmMetadata(BaseModel):
    """Core details about the law firm and the submission."""
    firm_name: str = Field(description="The name of the law firm.")
    practice_area: str = Field(description="The practice area being submitted for (e.g. Banking & Finance).")
    location: str = Field(description="The jurisdiction or location of the firm.")
    narrative_overview: str = Field(description="A brief summary of the firm's narrative or intro.")

class FilingFinding(BaseModel):
    """An administrative fact with literal source evidence, including conflicting alternatives."""
    field: Literal['departmentName','numPartners','numLawyers','contacts','departmentHeads']
    text_value: str = Field(default='', description='Explicit department name, never inferred from the target practice.')
    number_value: Optional[int] = Field(default=None, description='Department count only, never firm totals or a count of named biographies. Zero only if explicit.')
    people: List[ContactPerson] = Field(default_factory=list, description='Only explicitly identified interview contacts or department heads for the selected field. Do not promote marketing contacts, partners, or other key partners to those roles.')
    source_quote: str = Field(description='Contiguous verbatim passage identifying this fact AND its department/role scope. Omit finding if missing or ambiguous. Return separate findings for conflicting explicit alternatives.')

class SubmissionSchema(BaseModel):
    """The full structured representation of a law firm's practice submission."""
    filing_findings: List[FilingFinding] = Field(default_factory=list, description='Recover administrative facts from any source layout/language using literal evidence. Keep firm totals separate. Do not infer a current fact from multiple contradictory periods.')
    metadata: FirmMetadata = Field(description="Core details about the law firm.")
    department: DepartmentInfo = Field(default_factory=DepartmentInfo, description="Department-level information.")
    lawyers: List[LawyerProfile] = Field(default_factory=list, description="Lawyer profiles for B6 section.")
    contacts: List[ContactPerson] = Field(default_factory=list, description="Contact persons for A4 section.")
    matters: List[Matter] = Field(description="List of distinct legal matters found in the text.")



# =====================================================
# EDITORIAL REASONING ENGINE — Structured Output Schemas
# Based on Volume 0 (First Principles) and Volume II 
# (Editorial Reasoning Engine, Chapters 1-9)
# =====================================================



















# =====================================================
# SUBMISSION BLUEPRINT — Vol. VI, Chapter 15
# The structured planning object generated BEFORE writing.
# "The AI should not start writing. It should start DESIGNING."
# =====================================================




















# =====================================================
# EDITORIAL MEMORY — v7.0 Continuous Learning System
# Stores editorial decisions and lessons from past submissions
# to improve reasoning quality over time.
# =====================================================





# =====================================================
# PRACTICE INTELLIGENCE LAYER — v12.0
# Based on Editorial Intelligence Specification:
# "Practice Intelligence Layer — Interpretation Rules"
# Sections §1-§23: How RankPilot interprets practice-specific
# editorial knowledge.
# =====================================================

# v13.1: Simplified fallback schema for when the full PIL schema fails










