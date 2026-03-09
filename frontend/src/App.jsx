import React, { useState, useEffect } from "react";

const API = "/api";

// ─── Judicial Council form packets ────────────────────────────────────────────
const PACKETS = {
  initiatory: {
    title: "Initiatory Pleading Packet",
    description: "Forms required to open a new family law case in California Superior Court.",
    required: [
      { number: "FL-100", title: "Petition — Marriage/Domestic Partnership",       desc: "Primary petition form filed by petitioner to open the case.",           url: "https://www.courts.ca.gov/documents/fl100.pdf" },
      { number: "FL-110", title: "Summons (Family Law)",                            desc: "Must be served on the respondent together with the petition.",           url: "https://www.courts.ca.gov/documents/fl110.pdf" },
      { number: "FL-115", title: "Proof of Service of Summons",                    desc: "Filed after the respondent has been formally served.",                   url: "https://www.courts.ca.gov/documents/fl115.pdf" },
      { number: "FL-140", title: "Declaration of Disclosure",                      desc: "Cover sheet for mandatory financial disclosure.",                        url: "https://www.courts.ca.gov/documents/fl140.pdf" },
      { number: "FL-150", title: "Income and Expense Declaration",                 desc: "Required financial disclosure — income, expenses, and assets.",          url: "https://www.courts.ca.gov/documents/fl150.pdf" },
      { number: "FL-160", title: "Property Declaration",                           desc: "Itemized list of all community and separate property.",                  url: "https://www.courts.ca.gov/documents/fl160.pdf" },
    ],
    conditional: [
      { number: "FL-105", title: "Declaration Under UCCJEA",                       desc: "Required if minor children are involved.",                               url: "https://www.courts.ca.gov/documents/fl105.pdf",  forCaseTypes: ["child_custody","visitation","child_support","parentage"] },
      { number: "FL-311", title: "Child Custody and Visitation Application",       desc: "Attach if requesting custody or visitation orders at filing.",           url: "https://www.courts.ca.gov/documents/fl311.pdf",  forCaseTypes: ["child_custody","visitation"] },
      { number: "FL-342", title: "Child Support Information and Order Attachment", desc: "Attach if requesting child support orders at filing.",                   url: "https://www.courts.ca.gov/documents/fl342.pdf",  forCaseTypes: ["child_support"] },
      { number: "FL-343", title: "Spousal/Partner Support Order Attachment",       desc: "Attach if requesting spousal or partner support at filing.",             url: "https://www.courts.ca.gov/documents/fl343.pdf",  forCaseTypes: ["spousal_support","dissolution","legal_separation"] },
    ],
  },

  rfo: {
    title: "Request for Order Packet",
    description: "Forms required to request court orders on an existing family law case.",
    required: [
      { number: "FL-300", title: "Request for Order",                              desc: "Primary RFO form — states the orders requested and hearing date.",       url: "https://www.courts.ca.gov/documents/fl300.pdf" },
      { number: "MC-030", title: "Declaration",                                    desc: "Supporting declaration stating facts and basis for the request.",        url: "https://www.courts.ca.gov/documents/mc030.pdf" },
    ],
    conditional: [
      { number: "FL-311", title: "Child Custody and Visitation Application",       desc: "Required if requesting custody or visitation orders.",                   url: "https://www.courts.ca.gov/documents/fl311.pdf",  forCaseTypes: ["child_custody","visitation"] },
      { number: "FL-312", title: "Request for Child Abduction Prevention Orders",  desc: "Include if there is a risk of child abduction.",                        url: "https://www.courts.ca.gov/documents/fl312.pdf",  forCaseTypes: ["child_custody","visitation"] },
      { number: "FL-150", title: "Income and Expense Declaration",                 desc: "Required if requesting child or spousal support.",                       url: "https://www.courts.ca.gov/documents/fl150.pdf",  forCaseTypes: ["child_support","spousal_support","dissolution","legal_separation"] },
      { number: "FL-157", title: "Spousal/Partner Support Declaration Attachment", desc: "Include when requesting spousal or partner support.",                    url: "https://www.courts.ca.gov/documents/fl157.pdf",  forCaseTypes: ["spousal_support","dissolution","legal_separation"] },
      { number: "FL-158", title: "Supporting Declaration for Attorney Fees",       desc: "Include if requesting attorney fees and costs.",                        url: "https://www.courts.ca.gov/documents/fl158.pdf",  forCaseTypes: [] },
      { number: "FL-305", title: "Temporary Emergency (Ex Parte) Orders",          desc: "Include only when requesting emergency ex parte relief.",                url: "https://www.courts.ca.gov/documents/fl305.pdf",  forCaseTypes: ["dv"] },
      { number: "FL-321", title: "Witness List",                                   desc: "Required if witnesses will testify at the hearing.",                     url: "https://www.courts.ca.gov/documents/fl321.pdf",  forCaseTypes: [] },
    ],
  },

  stipulation: {
    title: "Stipulation & Order Packet",
    description: "Forms for agreed-upon orders submitted jointly without a contested hearing.",
    required: [
      { number: "FL-350", title: "Stipulation to Establish or Modify Child Support and Order", desc: "For agreed child support modifications.",                    url: "https://www.courts.ca.gov/documents/fl350.pdf" },
      { number: "FL-355", title: "Child Support Stipulation Attachment",           desc: "Attachment for additional child support terms.",                        url: "https://www.courts.ca.gov/documents/fl355.pdf" },
    ],
    conditional: [
      { number: "FL-180", title: "Judgment (Family Law)",                          desc: "If the stipulation constitutes a final judgment.",                       url: "https://www.courts.ca.gov/documents/fl180.pdf",  forCaseTypes: ["dissolution","legal_separation","nullity"] },
      { number: "FL-341", title: "Children's Holiday Schedule Attachment",         desc: "Include if stipulating to a holiday custody schedule.",                  url: "https://www.courts.ca.gov/documents/fl341.pdf",  forCaseTypes: ["child_custody","visitation"] },
      { number: "FL-150", title: "Income and Expense Declaration",                 desc: "Required when stipulating to support terms.",                            url: "https://www.courts.ca.gov/documents/fl150.pdf",  forCaseTypes: ["child_support","spousal_support"] },
    ],
  },

  dvpa: {
    title: "DVPA / Emergency Order Packet",
    description: "Forms to request a domestic violence restraining order. May be filed without a case number.",
    required: [
      { number: "DV-100", title: "Request for Domestic Violence Restraining Order", desc: "Primary form — describes the abuse and orders requested.",              url: "https://www.courts.ca.gov/documents/dv100.pdf" },
      { number: "DV-109", title: "Notice of Court Hearing",                         desc: "Completed by the court — sets the hearing date and time.",              url: "https://www.courts.ca.gov/documents/dv109.pdf" },
      { number: "DV-110", title: "Temporary Restraining Order (CLETS)",             desc: "Court issues this if the TRO is granted.",                             url: "https://www.courts.ca.gov/documents/dv110.pdf" },
    ],
    conditional: [
      { number: "DV-105", title: "Request for Child Custody and Visitation Orders", desc: "Include if children's custody or visitation is to be addressed.",      url: "https://www.courts.ca.gov/documents/dv105.pdf",  forCaseTypes: ["child_custody","visitation","dv"] },
      { number: "DV-108", title: "Request to Prohibit Firearm Purchase",            desc: "Include to prohibit respondent from purchasing firearms.",              url: "https://www.courts.ca.gov/documents/dv108.pdf",  forCaseTypes: ["dv"] },
      { number: "DV-115", title: "Request for Child Support and Spousal Support",   desc: "Include if support orders are needed alongside the DVRO.",              url: "https://www.courts.ca.gov/documents/dv115.pdf",  forCaseTypes: ["dv","child_support","spousal_support"] },
      { number: "FL-150", title: "Income and Expense Declaration",                  desc: "Required if support is requested.",                                    url: "https://www.courts.ca.gov/documents/fl150.pdf",  forCaseTypes: ["child_support","spousal_support"] },
    ],
  },

  mediation_action: {
    title: "Mediation & ADR Referral",
    description: "Forms and process for court-connected mediation and alternative dispute resolution.",
    required: [
      { number: "FL-300", title: "Request for Order (to request ADR referral)",    desc: "File an RFO requesting the court to order mediation or ADR.",           url: "https://www.courts.ca.gov/documents/fl300.pdf" },
    ],
    conditional: [
      { number: "FL-311", title: "Child Custody and Visitation Application",       desc: "Include if custody or visitation is the subject of mediation.",         url: "https://www.courts.ca.gov/documents/fl311.pdf",  forCaseTypes: ["child_custody","visitation"] },
    ],
  },

  trial: {
    title: "Trial Preparation Packet",
    description: "Forms and disclosures required for a contested family law trial.",
    required: [
      { number: "FL-321", title: "Witness List",                                   desc: "List all witnesses you intend to call at trial.",                        url: "https://www.courts.ca.gov/documents/fl321.pdf" },
      { number: "FL-322", title: "Exhibit List",                                   desc: "List all exhibits you intend to introduce at trial.",                    url: "https://www.courts.ca.gov/documents/fl322.pdf" },
    ],
    conditional: [
      { number: "FL-150", title: "Income and Expense Declaration",                 desc: "Must be current if support is at issue.",                               url: "https://www.courts.ca.gov/documents/fl150.pdf",  forCaseTypes: ["child_support","spousal_support","dissolution"] },
      { number: "FL-160", title: "Property Declaration",                           desc: "Required if property division is at issue.",                            url: "https://www.courts.ca.gov/documents/fl160.pdf",  forCaseTypes: ["property","dissolution"] },
    ],
  },

  judgment: {
    title: "Judgment Packet",
    description: "Forms required to enter a final family law judgment.",
    required: [
      { number: "FL-180", title: "Judgment (Family Law)",                          desc: "Primary judgment form — the final court order resolving the case.",     url: "https://www.courts.ca.gov/documents/fl180.pdf" },
      { number: "FL-190", title: "Notice of Entry of Judgment",                   desc: "Serves notice of the judgment on both parties.",                        url: "https://www.courts.ca.gov/documents/fl190.pdf" },
    ],
    conditional: [
      { number: "FL-170", title: "Declaration for Default or Uncontested Dissolution", desc: "Required for default or uncontested dissolution.",                  url: "https://www.courts.ca.gov/documents/fl170.pdf",  forCaseTypes: ["dissolution","legal_separation","nullity"] },
      { number: "FL-341", title: "Children's Holiday Schedule Attachment",         desc: "Include if custody includes a holiday schedule.",                       url: "https://www.courts.ca.gov/documents/fl341.pdf",  forCaseTypes: ["child_custody","visitation"] },
      { number: "FL-342", title: "Child Support Information and Order Attachment", desc: "Include if judgment contains child support orders.",                    url: "https://www.courts.ca.gov/documents/fl342.pdf",  forCaseTypes: ["child_support"] },
      { number: "FL-343", title: "Spousal/Partner Support Order Attachment",       desc: "Include if judgment contains spousal or partner support orders.",       url: "https://www.courts.ca.gov/documents/fl343.pdf",  forCaseTypes: ["spousal_support","dissolution","legal_separation"] },
      { number: "FL-344", title: "Property Order Attachment to Judgment",          desc: "Include if judgment divides community property.",                       url: "https://www.courts.ca.gov/documents/fl344.pdf",  forCaseTypes: ["property","dissolution","legal_separation"] },
    ],
  },
};

// ─── County filing info ───────────────────────────────────────────────────────
const COUNTY_INFO = {
  la_county: {
    courthouse: "Stanley Mosk Courthouse — 111 N. Hill St., Los Angeles, CA 90012",
    division: "Family Law Division",
    phone: "(213) 830-0803",
    efiling: true,
    efilingUrl: "https://portal-lasc.journaltech.com/",
    selfHelp: "https://www.lacourt.org/division/civil/CI/pages/cp/FamilyLaw.aspx",
    note: "E-filing mandatory for represented parties. Electronic service (eService) for family law cases required from May 1, 2025. Self-represented litigants may still file in person. Multiple district courthouses serve different zip codes — confirm your filing location.",
  },
  san_joaquin_county: {
    courthouse: "Stockton Courthouse — 180 E. Weber Ave., Stockton, CA 95202",
    division: "Family Law Department",
    phone: "(209) 992-5695",
    efiling: true,
    efilingUrl: "https://appfile.sjcourts.org/",
    selfHelp: "https://www.sjcourts.org/self-help/family-law/",
    note: "E-filing mandatory through the court's own portal (appfile.sjcourts.org). Family Law Facilitator available on-site for self-represented parties. Branch courthouses in Tracy and Manteca.",
  },
  santa_clara_county: {
    courthouse: "Old Courthouse — 161 N. First St., San Jose, CA 95113",
    division: "Family Law Division",
    phone: "(408) 882-2100",
    efiling: true,
    efilingUrl: "https://santaclara.courts.ca.gov/forms-filing/e-filing",
    selfHelp: "https://santaclara.courts.ca.gov/self-help/self-help-topics/self-help-family",
    note: "E-filing mandatory for represented parties in family, civil, and probate. Email service of court notices required from July 2025. Self-Help Center open weekdays — appointment recommended.",
  },
  san_diego_county: {
    courthouse: "San Diego Central Courthouse — 1100 Union St., San Diego, CA 92101",
    division: "Family Law Division (Room 450, 4th Floor)",
    phone: "(619) 844-2799",
    efiling: true,
    efilingUrl: "https://efsp.odysseyefileca.com/",
    selfHelp: "https://www.sdcourt.ca.gov/sdcourt/familyandchildren2/familylawbusinessoffice",
    note: "E-filing available via Odyssey eFileCA — not yet mandatory for family law. Multiple courthouse locations countywide; confirm filing location based on case type and address.",
  },
  orange_county: {
    courthouse: "Lamoreaux Justice Center — 341 The City Drive South, Orange, CA 92868",
    division: "Family Law Division",
    phone: "(657) 622-6069",
    efiling: true,
    efilingUrl: "https://www.occourts.org/forms-filing/efiling",
    selfHelp: "https://www.occourts.org/divisions/family-law",
    note: "E-filing mandatory for represented parties. Self-Help Center and Family Law Facilitator available at Lamoreaux Justice Center.",
  },
  riverside_county: {
    courthouse: "Riverside Family Law Courthouse — 3535 10th St., Riverside, CA 92501",
    division: "Family Law Division",
    phone: "(951) 777-3147",
    efiling: true,
    efilingUrl: "https://www.riverside.courts.ca.gov/forms-filing/esubmit",
    selfHelp: "https://www.riverside.courts.ca.gov/divisions/family-law",
    note: "Uses eSubmit system (not standard eFiling) — documents submitted electronically via the court's own portal. Not mandatory but strongly preferred. Multiple courthouse locations; confirm filing location.",
  },
  sacramento_county: {
    courthouse: "William R. Ridgeway Family Relations Courthouse — 3341 Power Inn Rd., Sacramento, CA 95826",
    division: "Family Relations Court",
    phone: "(916) 875-3400",
    efiling: true,
    efilingUrl: "https://www.saccourt.ca.gov/family/filing-serving-papers.aspx",
    selfHelp: "https://www.saccourt.ca.gov/family/in-person-assistance.aspx",
    note: "Local enrollment forms FL/E-LP-665 (party) and FL/E-LP-666 (attorney) required at case opening. Self-Help Center in Room 113; open weekdays 8:30 a.m.–noon and 1:30–4 p.m. (Mon–Thu).",
  },
  alameda_county: {
    courthouse: "René C. Davidson Courthouse — 1225 Fallon St., Oakland, CA 94612",
    division: "Family Law Division",
    phone: "(510) 891-6000",
    efiling: true,
    efilingUrl: "https://efsp-alameda.ecourt.com/",
    selfHelp: "https://www.alameda.courts.ca.gov/divisions/family-law",
    note: "E-filing mandatory for represented parties; optional for self-represented litigants. Fax filing still available for family law. Remote appearances available — file Judicial Council Form RA-010.",
  },
  san_bernardino_county: {
    courthouse: "Historic Courthouse — 351 N. Arrowhead Ave., San Bernardino, CA 92415",
    division: "Family Law Division",
    phone: "(909) 384-1888",
    efiling: false,
    selfHelp: "https://sanbernardino.courts.ca.gov/divisions/family-court-services",
    note: "E-filing voluntary for family law — self-represented parties are exempt from mandatory eFiling but encouraged to use it. Clerk's Office hours: Mon–Fri 8 a.m.–2 p.m.",
  },
  san_francisco_county: {
    courthouse: "Civic Center Courthouse — 400 McAllister St., San Francisco, CA 94102",
    division: "Unified Family Court",
    phone: "(415) 551-3600",
    efiling: true,
    efilingUrl: "https://sf.courts.ca.gov/online-services/e-filing",
    selfHelp: "https://sf.courts.ca.gov/divisions/unified-family-court/family-law",
    note: "E-filing mandatory for all represented parties. Unified Family Court handles dissolution, custody, support, DVRO, and parentage. All papers must be e-filed in a single transaction per pleading.",
  },
  fresno_county: {
    courthouse: "B.F. Sisk Courthouse — 1130 O St., Fresno, CA 93724",
    division: "Family Law Division",
    phone: "(559) 457-2000",
    efiling: true,
    efilingUrl: "https://odysseyefileca.com/",
    selfHelp: "https://www.fresno.courts.ca.gov/self-help/family-law",
    note: "E-filing available via Odyssey eFileCA for represented parties. Family Law Facilitator available weekdays. Confirm courthouse location based on case assignment.",
  },
  ventura_county: {
    courthouse: "Ventura Courthouse — 800 S. Victoria Ave., Ventura, CA 93009",
    division: "Family Law Division",
    phone: "(805) 289-8900",
    efiling: true,
    efilingUrl: "https://ventura.courts.ca.gov/forms-filing/efiling",
    selfHelp: "https://ventura.courts.ca.gov/self-help/family-law",
    note: "E-filing available for represented parties. Family Law Facilitator on-site. Multiple divisions handle family law — confirm assignment at filing.",
  },
  contra_costa_county: {
    courthouse: "Wakefield Taylor Courthouse — 725 Court St., Martinez, CA 94553",
    division: "Family Law Division",
    phone: "(925) 608-1000",
    efiling: true,
    efilingUrl: "https://www.cc-courts.org/online-services/efiling",
    selfHelp: "https://www.cc-courts.org/self-help/family-law",
    note: "E-filing mandatory for represented parties in family law as of January 2025. Family Law Facilitator available Mon–Fri. Remote appearance requests must be filed 3 court days in advance.",
  },
  san_mateo_county: {
    courthouse: "Hall of Justice — 400 County Center, Redwood City, CA 94063",
    division: "Family Law Division",
    phone: "(650) 261-5100",
    efiling: true,
    efilingUrl: "https://sanmateo.courts.ca.gov/forms-filing/efiling",
    selfHelp: "https://sanmateo.courts.ca.gov/self-help/family-law",
    note: "E-filing mandatory for represented parties in family law. Family Law Facilitator available weekdays — appointments recommended. Section 5 of local rules governs family law proceedings.",
  },
};

// ─── County-specific local forms ──────────────────────────────────────────────
const LOCAL_FORMS = {
  la_county: {
    initiatory: [
      { number: "FAM020", title: "Family Law Case Cover Sheet — Certificate of Grounds for Assignment to District", desc: "Mandatory with every first paper filed in LA Superior Court. Identifies the case type and certifies the basis for district assignment.", url: "https://www.lacourt.org/forms/pdf/FAM020.pdf" },
    ],
  },
  sacramento_county: {
    initiatory: [
      { number: "FL/E-LP-665", title: "Family Law Case Participant Enrollment Form (Party)", desc: "Mandatory local form for all new family law cases. Required for court e-filing system enrollment — filed by self-represented parties.", url: "https://www.saccourt.ca.gov/pdf-content/pca/case-participant-enrollment-form-fl-party.pdf" },
      { number: "FL/E-LP-666", title: "Family Law Case Participant Enrollment Form (Attorney of Record)", desc: "Mandatory local form for represented parties. Filed by the attorney of record at case opening for e-filing enrollment.", url: "https://www.saccourt.ca.gov/family/docs/fl-666.pdf" },
    ],
  },
  orange_county: {
    trial: [
      { number: "L-0031", title: "At Issue Memorandum for Trial Setting", desc: "Required to request a trial date in Orange County Superior Court. Confirms the case is at issue and ready for trial.", url: "https://www.occourts.org/forms-filing/rules-court" },
    ],
  },
  san_bernardino_county: {
    trial: [
      { number: "SB-12389", title: "At-Issue Memorandum", desc: "Required to set contested issues for trial in San Bernardino County Superior Court.", url: "https://sanbernardino.courts.ca.gov/forms-filing/local-rules-court" },
    ],
  },
  san_francisco_county: {
    trial: [
      { number: "SFUFC-11.11", title: "At Issue Memorandum", desc: "Required to set the case for trial in San Francisco Unified Family Court.", url: "https://sf.courts.ca.gov/forms-fees/local-forms" },
    ],
  },
  alameda_county: {
    rfo: [
      { number: "ALA FL-010", title: "Declaration of Notice re Application for Emergency Order", desc: "Required when filing for emergency (ex parte) orders in Alameda County Family Court.", url: "https://www.alameda.courts.ca.gov/divisions/family-law/rules-forms" },
    ],
    dvpa: [
      { number: "ALA FL-010", title: "Declaration of Notice re Application for Emergency Order", desc: "Required when seeking an emergency restraining order in Alameda County Family Court.", url: "https://www.alameda.courts.ca.gov/divisions/family-law/rules-forms" },
    ],
  },
};
const PROCESS_FLOW = [
  {
    id: "filing", number: "01", label: "Petition & Filing", sublabel: "Initiation",
    branches: [
      { id: "rfo",         label: "Request for Order", variant: "default" },
      { id: "stipulation", label: "Stipulation",        variant: "default" },
      { id: "dvpa",        label: "DVPA / Emergency",   variant: "urgent"  },
    ],
  },
  {
    id: "conferences", number: "02", label: "Case Conferences", sublabel: "Status & Resolution",
    branches: [
      { id: "emergency_hearing", label: "Emergency Hearings", variant: "urgent"  },
      { id: "dcss",              label: "DCSS Hearings",       variant: "default" },
      { id: "mediation_step",    label: "Mediation & ADR",     variant: "default" },
      { id: "parentage_step",    label: "Parentage",           variant: "default" },
    ],
  },
  {
    id: "trial", number: "03", label: "Trial", sublabel: "Contested Proceedings",
    branches: [],
  },
  {
    id: "judgment", number: "04", label: "Judgment", sublabel: "Final Resolution", type: "end",
    branches: [
      { id: "contested",    label: "Contested",  variant: "default" },
      { id: "stipulated_j", label: "Stipulated", variant: "default" },
      { id: "default_j",    label: "Default",    variant: "default" },
    ],
  },
];

const TRACKS = [
  {
    id: "new_case",
    label: "Opening a New Case",
    desc: "File a petition to start a new family law case",
    allowedCaseTypes: ["dissolution_family","dv","parentage","name_change"],
    allowedActions:   ["initiatory","dvpa"],
  },
  {
    id: "existing_case",
    label: "Filing in an Existing Case",
    desc: "File a motion, order, or other document in a case already open",
    allowedCaseTypes: ["dissolution_family","child_custody","visitation",
                       "child_support","spousal_support","property","dv","parentage","mediation","name_change"],
    allowedActions:   ["rfo","stipulation","dvpa","mediation_action","trial","judgment"],
  },
];

const ACTION_TYPES = [
  { id: "initiatory",      label: "Initiatory Pleading",         desc: "Petition, Summons, and required forms to open the case",              flowNodes: ["filing"],                          forCaseTypes: ["dissolution_family","dv","parentage","name_change"] },
  { id: "rfo",             label: "Request for Order (RFO)",      desc: "Temporary orders for custody, support, or property",                  flowNodes: ["rfo","conferences"],               forCaseTypes: ["dissolution_family","child_custody","visitation","child_support","spousal_support","property","dv","parentage"] },
  { id: "stipulation",     label: "Stipulation / Agreement",      desc: "Agreed-upon orders submitted jointly without a contested hearing",    flowNodes: ["stipulation"],                     forCaseTypes: ["dissolution_family","child_custody","visitation","child_support","spousal_support","property","parentage"] },
  { id: "dvpa",            label: "DVPA / Emergency Order",       desc: "Domestic violence prevention or emergency protective orders",         flowNodes: ["dvpa","emergency_hearing"],         forCaseTypes: ["dv","dissolution_family","parentage","child_custody"] },
  { id: "mediation_action",label: "Mediation & ADR",              desc: "Custody mediation or alternative dispute resolution referral",        flowNodes: ["mediation_step","conferences"],     forCaseTypes: ["dissolution_family","child_custody","visitation","parentage"] },
  { id: "trial",           label: "Trial",                        desc: "Contested trial proceedings and trial readiness conference",          flowNodes: ["trial"],                           forCaseTypes: ["dissolution_family","child_custody","visitation","child_support","spousal_support","property","dv","parentage"] },
  { id: "judgment",        label: "Judgment",                     desc: "Contested, stipulated, or default final judgment",                    flowNodes: ["judgment"],                        forCaseTypes: ["dissolution_family","child_custody","child_support","spousal_support","property","parentage"] },
];

const CASE_TYPES = [
  { id: "dissolution_family", label: "Dissolution / Legal Separation / Nullity", desc: "Select this option for any of these — check the appropriate box on FL-100 when filing.", keywords: ["dissolution","divorce","marital","marriage","domestic partner","legal separation","separation","nullity","annulment","void"] },
  { id: "child_custody",    label: "Child Custody",             keywords: ["custody","child custody","legal custody","physical custody","parenting plan"] },
  { id: "visitation",       label: "Child Visitation",          keywords: ["visitation","parenting time","supervised visitation"] },
  { id: "child_support",    label: "Child Support",             keywords: ["child support","DCSS","support order","support commissioner"] },
  { id: "spousal_support",  label: "Spousal Support",           keywords: ["spousal support","alimony","partner support"] },
  { id: "property",         label: "Property Division",         keywords: ["property","asset","community property","division"] },
  { id: "dv",               label: "Domestic Violence",         keywords: ["domestic violence","DVPA","protective order","restraining order"] },
  { id: "parentage",        label: "Parentage / Paternity",     keywords: ["parentage","paternity","parent-child","gestational surrogacy"] },
  { id: "mediation",        label: "Mediation & ADR",           keywords: ["mediation","ADR","alternative dispute"] },
  { id: "name_change",      label: "Name Change",               keywords: ["name change","name"] },
];

// ─── Helpers ──────────────────────────────────────────────────────────────────
function matchRules(rules, keywords, countySlug) {
  const lower = (keywords || []).map(k => k.toLowerCase());
  return rules.filter(r => {
    if (countySlug && r.county_slug !== countySlug) return false;
    if (!lower.length) return true;
    const text = `${r.title} ${r.content}`.toLowerCase();
    return lower.some(k => text.includes(k));
  });
}

function countyColor(slug) {
  const p = ["#5C4033","#2E4057","#4A5240","#6B3A3A","#2D5016","#1B4F72"];
  let h = 0;
  for (let i = 0; i < slug.length; i++) h = slug.charCodeAt(i) + ((h << 5) - h);
  return p[Math.abs(h) % p.length];
}

// ─── Flowchart ────────────────────────────────────────────────────────────────
function FlowConnector() {
  return <div className="flow-conn"><div className="flow-conn__line"/><div className="flow-conn__arrow"/></div>;
}

function FlowCard({ node, lit, size }) {
  return (
    <div className={["flow-card",`flow-card--${size}`,node.type==="end"?"flow-card--end":"",node.variant==="urgent"?"flow-card--urgent":"",lit?"flow-card--lit":""].filter(Boolean).join(" ")}>
      {node.number && <span className="flow-card__number">{node.number}</span>}
      <span className="flow-card__body">
        <span className="flow-card__label">{node.label}</span>
        {node.sublabel && <span className="flow-card__sublabel">{node.sublabel}</span>}
      </span>
    </div>
  );
}

function Flowchart({ litNodes }) {
  return (
    <div className="flowchart">
      {PROCESS_FLOW.map((step, i) => (
        <div key={step.id} className="flow-section">
          {i > 0 && <FlowConnector />}
          <FlowCard node={step} size="main" lit={litNodes.has(step.id)} />
          {step.branches?.length > 0 && (
            <div className="branch-section">
              <div className="branch-section__bar"/>
              <div className="branch-section__nodes">
                {step.branches.map(b => (
                  <div key={b.id} className="branch-col">
                    <div className="branch-col__drop"/>
                    <FlowCard node={b} size="branch" lit={litNodes.has(b.id)} />
                  </div>
                ))}
              </div>
              <div className="branch-section__bar branch-section__bar--bottom"/>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

// ─── Step wizard ──────────────────────────────────────────────────────────────
function ResultHeader({ county, caseType, action, onBack }) {
  const packet = action ? PACKETS[action.id] : null;
  return (
    <div className="packet__header">
      <div>
        <h2 className="packet__title">{packet?.title || `${action?.label} Packet`}</h2>
        <p className="packet__meta">{caseType?.label} &nbsp;·&nbsp; {county?.name} Superior Court</p>
        {packet?.description && <p className="packet__desc">{packet.description}</p>}
      </div>
      <div className="packet__header-btns">
        <button className="back-btn" onClick={onBack}>← Change</button>
      </div>
    </div>
  );
}

function IntakeForm({ counties, onSubmit }) {
  const [countySearch, setCountySearch] = React.useState("");
  const [county, setCounty]             = React.useState(null);
  const [trackId, setTrackId]           = React.useState("");
  const [caseTypeId, setCaseTypeId]     = React.useState("");
  const [actionId, setActionId]         = React.useState("");

  const track    = TRACKS.find(t => t.id === trackId) || null;
  const caseType = CASE_TYPES.find(ct => ct.id === caseTypeId) || null;
  const action   = ACTION_TYPES.find(a => a.id === actionId) || null;

  const filteredCounties = counties.filter(c =>
    c.name.toLowerCase().includes(countySearch.toLowerCase())
  );
  const allowedCaseTypes = track
    ? CASE_TYPES.filter(ct => track.allowedCaseTypes.includes(ct.id))
    : [];
  const allowedActions = (track && caseType)
    ? ACTION_TYPES.filter(a => track.allowedActions.includes(a.id) && a.forCaseTypes.includes(caseType.id))
    : [];

  const canSubmit = county && track && caseType && action;
  const handleTrack    = (id) => { setTrackId(id); setCaseTypeId(""); setActionId(""); };
  const handleCaseType = (id) => { setCaseTypeId(id); setActionId(""); };

  return (
    <div className="intake-form">
      <div className="intake-form__field">
        <label className="intake-form__label">County</label>
        {county ? (
          <div className="intake-form__selected" onClick={() => { setCounty(null); setCountySearch(""); }}>
            {county.name} Superior Court <span className="intake-form__change">change</span>
          </div>
        ) : (
          <>
            <input
              className="intake-form__input"
              placeholder="Search county…"
              value={countySearch}
              onChange={e => setCountySearch(e.target.value)}
              autoFocus
            />
            {countySearch.length > 0 && (
              <div className="intake-form__dropdown">
                {filteredCounties.length > 0
                  ? filteredCounties.map(c => (
                      <div key={c.slug} className="intake-form__option" onClick={() => { setCounty(c); setCountySearch(""); }}>
                        {c.name}
                      </div>
                    ))
                  : <div className="intake-form__option intake-form__option--empty">No counties found</div>
                }
              </div>
            )}
          </>
        )}
      </div>

      {county && (
        <div className="intake-form__field">
          <label className="intake-form__label">Filing Type</label>
          <div className="intake-form__track-group">
            {TRACKS.map(t => (
              <button
                key={t.id}
                className={`intake-form__track-btn${trackId === t.id ? " intake-form__track-btn--active" : ""}`}
                onClick={() => handleTrack(t.id)}
              >
                <span className="intake-form__track-label">{t.label}</span>
                <span className="intake-form__track-desc">{t.desc}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {track && (
        <div className="intake-form__field">
          <label className="intake-form__label">Case Type</label>
          <select className="intake-form__select" value={caseTypeId} onChange={e => handleCaseType(e.target.value)}>
            <option value="">— Select case type —</option>
            {allowedCaseTypes.map(ct => (
              <option key={ct.id} value={ct.id}>{ct.label}</option>
            ))}
          </select>
          {caseType?.desc && <p className="intake-form__hint">{caseType.desc}</p>}
        </div>
      )}

      {caseType && (
        <div className="intake-form__field">
          <label className="intake-form__label">Action</label>
          <select className="intake-form__select" value={actionId} onChange={e => setActionId(e.target.value)}>
            <option value="">— Select action —</option>
            {allowedActions.map(a => (
              <option key={a.id} value={a.id}>{a.label}</option>
            ))}
          </select>
          {action?.desc && <p className="intake-form__hint">{action.desc}</p>}
        </div>
      )}

      {canSubmit && (
        <button className="intake-form__submit" onClick={() => onSubmit({ county, track, caseType, action })}>
          Show Packet →
        </button>
      )}
    </div>
  );
}

// ─── Packet results ───────────────────────────────────────────────────────────
function FormRow({ form, highlighted }) {
  return (
    <div className={`form-row${highlighted ? " form-row--highlighted" : ""}`}>
      <div className="form-row__left">
        <span className="form-row__number">{form.number}</span>
        {highlighted && <span className="form-row__tag">Likely needed</span>}
      </div>
      <div className="form-row__body">
        <span className="form-row__title">{form.title}</span>
        {form.desc && <span className="form-row__desc">{form.desc}</span>}
        {form.when && <span className="form-row__when">↳ {form.when}</span>}
      </div>
      <a href={form.url} target="_blank" rel="noreferrer" className="form-row__dl" title="Download form PDF">
        ↓ PDF
      </a>
    </div>
  );
}

function PacketResults({ county, caseType, action, allRules, onReset, onBack }) {
  const packet = PACKETS[action.id];
  const countyInfo = COUNTY_INFO[county.slug];
  const caseKeywords = caseType?.keywords || [];
  const actionKeywords = action ? ACTION_TYPES.find(a => a.id === action.id) : null;
  const keywords = [...caseKeywords, ...(actionKeywords?.flowNodes?.flatMap(n => {
    const step = PROCESS_FLOW.flatMap(s => [s, ...(s.branches||[])]).find(x => x.id === n);
    return step?.keywords || [];
  }) || [])];
  const rules = matchRules(allRules, [...caseKeywords, ...(PACKETS[action.id]?.required?.flatMap(f => [f.number]) || [])], county.slug);

  return (
    <div className="packet">


      {/* Forms */}
      {packet && (
        <>
          <section className="packet__section">
            <div className="packet__section-label">
              <span className="label-dot label-dot--required"/>
              Required Forms
            </div>
            <div className="form-list">
              {packet.required.map(f => <FormRow key={f.number} form={f} highlighted={false} />)}
            </div>
          </section>

          {packet.conditional?.length > 0 && (
            <section className="packet__section">
              <div className="packet__section-label">
                <span className="label-dot label-dot--conditional"/>
                Conditional Forms — include based on what you are requesting
              </div>
              <div className="form-list">
                {packet.conditional.map(f => (
                  <FormRow
                    key={f.number}
                    form={f}
                    highlighted={f.forCaseTypes?.includes(caseType?.id)}
                  />
                ))}
              </div>
            </section>
          )}
        </>
      )}

      {/* County local forms */}
      {LOCAL_FORMS[county.slug]?.[action.id]?.length > 0 && (
        <section className="packet__section">
          <div className="packet__section-label">
            <span className="label-dot label-dot--local"/>
            {county.name} Local Forms — Required by Local Rule
          </div>
          <div className="form-list">
            {LOCAL_FORMS[county.slug][action.id].map(f => (
              <FormRow key={f.number} form={f} highlighted={true} />
            ))}
          </div>
        </section>
      )}

      {/* County filing info */}
      {countyInfo && (
        <section className="packet__section">
          <div className="packet__section-label">
            <span className="label-dot label-dot--county"/>
            {county.name} Superior Court — Filing Information
          </div>
          <div className="county-info">
            <div className="county-info__row"><span className="county-info__key">Courthouse</span><span>{countyInfo.courthouse}</span></div>
            <div className="county-info__row"><span className="county-info__key">Division</span><span>{countyInfo.division}</span></div>
            <div className="county-info__row"><span className="county-info__key">Phone</span><span>{countyInfo.phone}</span></div>
            <div className="county-info__row"><span className="county-info__key">E-Filing</span><span>{countyInfo.efiling ? (countyInfo.efilingUrl ? <a href={countyInfo.efilingUrl} target="_blank" rel="noreferrer" className="county-info__link">Mandatory — File Online →</a> : "Available") : "Not available — file in person"}</span></div>
            <div className="county-info__row"><span className="county-info__key">Self-Help</span><a href={countyInfo.selfHelp} target="_blank" rel="noreferrer" className="county-info__link">Self-Help Center →</a></div>
            {countyInfo.note && <div className="county-info__note">{countyInfo.note}</div>}
          </div>
        </section>
      )}

      

    </div>
  );
}

// ─── App ──────────────────────────────────────────────────────────────────────
export default function App() {
  const [allRules, setAllRules]   = useState([]);
  const [counties, setCounties]   = useState([]);
  const [loading, setLoading]     = useState(true);
  const [result, setResult]       = useState(null); // { county, track, caseType, action }

  useEffect(() => {
    Promise.all([
      fetch(`${API}/rules`).then(r => r.json()),
      fetch(`${API}/counties`).then(r => r.json()),
    ]).then(([rules, cnts]) => { setAllRules(rules); setCounties(cnts); })
      .finally(() => setLoading(false));
  }, []);

  const litNodes = new Set(result?.action?.flowNodes || []);

  return (
    <div className="app">
      <header className="site-header">
        <span className="site-header__seal">⚖</span>
        <div>
          <h1 className="site-header__title">California Family Law</h1>
          <p className="site-header__sub">Local Rules Reference</p>
        </div>
      </header>

      {loading ? <div className="loading-screen">Loading…</div> : (
        <div className="workspace">
          <div className="flow-pane">
            <div className="pane-label">Family Law Process</div>
            <Flowchart litNodes={litNodes} />
          </div>

          <div className="right-pane">
            {result ? (
              <>
                <ResultHeader
                  county={result.county} caseType={result.caseType} action={result.action}
                  onBack={() => setResult(null)}
                />
                <PacketResults
                  county={result.county} caseType={result.caseType} action={result.action}
                  allRules={allRules}
                  onReset={() => setResult(null)}
                  onBack={() => setResult(null)}
                />
              </>
            ) : (
              <>
                <div className="packet__header">
                  <div>
                    <h2 className="packet__title">California Family Law</h2>
                    <p className="packet__meta">Local Rules Reference</p>
                  </div>
                </div>
                <IntakeForm counties={counties} onSubmit={setResult} />
              </>
            )}
          </div>
        </div>
      )}

      <footer className="site-footer">
        For professional legal reference only — verify all rules and forms with official court sources before filing.
      </footer>
    </div>
  );
}
