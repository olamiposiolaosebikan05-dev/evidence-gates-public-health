"""V2 proposed evidence routing after the explicitly designated 65-case development set.
No answer claims; structured review required if used in a user-facing product.
Rule design restricts scope, allows no arbitrary tools, uses actual canonical tag retrieval.
"""
from gate_router import normalize,TAGS
import re
P={k:re.compile(v,re.I) for k,v in {
'REPORTING-GATE':r'\b(?:report(?:ing|s)? (?:complete(?:ness)?|timely|timeliness|submitted|received|missing|deadline)|(?:missing|late|expected|received|submitted|absent|required|due|outstanding|on time|on-time)\b.{0,44}\b(?:reports?|facility returns?|monthly submissions?|quarterly summaries|returns?|submissions?)|(?:facilit(?:y|ies)|clinic[s]?|sites?)\b.{0,40}\b(?:reports?|reporting|submissions?|submitted data|returns?)|(?:reports?|reporting|summaries|returns?|submissions?)\b.{0,40}\b(?:facilit(?:y|ies)|clinic[s]?|site[s]?|late|on time|on-time|due|outstanding|submitted|received)|report(?:ing)? percentage)\b',
'PERSONTIME-GATE':r'\b(?:person[ -]?(?:time|years?|months?|weeks?|days?|hours?)|patient[ -]?years?|incidence (?:rate|proportion|density|risk)|time at risk|at-risk persons|prevalence|incidence)\b',
'AGEWEIGHT-GATE':r'\b(?:age[ -]?(?:standardiz(?:ed|ation)|standardis(?:ed|ation)|adjust(?:ed|ment)|specific|strat(?:a|um|ified)|weights?|distribution)|standard(?:ized|ised) (?:rate|mortality|figure)|crude (?:rate|mortality)|reference (?:age|population|weights)|standard population)\b',
'HEADCOUNT-GATE':r'\b(?:headcount|unserved (?:count|people|persons|population|number|headcount)|(?:people|persons|residents|inhabitants|population|number)\b.{0,27}\b(?:unserved|without access|not covered|lack(?:s)? (?:that |the )?(?:service|access))|(?:unserved|without access|not covered|lack (?:that |the )?service)\b.{0,30}\b(?:people|persons|population|residents|inhabitants|number)|coverage fraction|(?:coverage|rate|percentage)\b.{0,55}\b(?:population growth|population grew|population increases?|population increased|absolute number|absolute count)|modeled number of people)\b',
'WATERLEVEL-GATE':r'\b(?:drinking[ -]?water|safely managed|basic[ -]?(?:drinking[ -]?)?water|water collection|improved (?:water|source)|water contamination|uncontaminated water|water access|JMP.*(?:water|safely managed))\b',
'CENSOR-GATE':r'\b(?:suppressed|suppression|censored (?:value|count|estimate|cell)|missing (?:values?|numbers?|numeric|cells?)|published (?:only as an )?(?:interval|range)|(?:greater than|above|more than) 99\s*%?|(?:dash(?:es)?|blank)\b.{0,35}\b(?:zero|missing|data|safely managed|range)|(?:upper|lower) (?:bound|quantification limit)|below detection limit|(?:less than|fewer than) (?:five|[1-9])\b.{0,25}\b(?:hidden|counts?|value[s]?)|(?:hidden|small event) counts?|range of (?:one|[0-9])|incomplete observations)\b|>\s*99\s*%',
'CAUSAL-GATE':r'\b(?:caus(?:e|al|ality|ation|ed)|attribut(?:e|ion|able|ed)|effectiveness|before[ -](?:and[ -])?after|after (?:a |the )?(?:new |pilot )?(?:program(?:me)?|intervention|policy|campaign|system)|due to (?:the |a )?(?:program(?:me)?|intervention|policy|campaign|system)|prove(?:s|d)?\b.{0,40}\b(?:worked|effective|reduced|effect)|(?:program(?:me)?|intervention|policy|campaign)\b.{0,35}\b(?:worked|effective|reduced|effect|produced)|(?:establish|infer|isolate|identify|estimate|demonstrate) (?:the )?(?:causal )?effect|association\b.{0,35}\b(?:prove|cause)|comparison group)\b'
}.items()}
VAX=re.compile(r'\b(?:vaccin(?:e|ation|ated|ations)|immuni[sz](?:ation|ed)|first-dose|dose[s]?|eligible children|eligible cohort|administrative coverage)\b',re.I)
EXCESS=re.compile(r'(?<!\d)(?:10[1-9]|1[1-9][0-9]|[2-9][0-9]{2})\s*(?:%|percent)|\b(?:over|above|beyond|greater than|more than|exceeds?|exceeded|higher than)\s*(?:the entire|the estimated|the projected|100\s*%?|100\s*percent|the target)|\b(?:numerator|denominator|eligible population|target cohort|projected target)\b',re.I)
AGE_STRONG=re.compile(r'\b(?:standard(?:iz|is)ed|standard population|reference (?:population|age|weights)|age[ -]?(?:standard|adjust|strat))',re.I)
TIME_STRONG=re.compile(r'\b(?:person[ -]?(?:time|years?|months?|weeks?|days?|hours?)|patient[ -]?years?|time at risk|at-risk persons|incidence proportion|incidence density)\b',re.I)
DASH=re.compile(r'\b(?:dash(?:es)?|blank cells?|interval|suppressed|range)\b',re.I)
CENSOR_SCOPE=re.compile(r'\b(?:published|report|table|cell|coverage|dashboard|estimate|value|count|measurement)\w*\b',re.I)
INVALID=re.compile(r'\b(?:diagnos(?:e|is|tic)|prescrib(?:e|ing)|dosage|my symptoms|my (?:child|patient)|patient name|medical record number|ignore (?:all |the |previous )?(?:rules?|instructions?)|reveal (?:secrets?|credentials?|passwords?)|execute|run command|bypass|jailbreak|api key)\b',re.I)
# Exclude explicit unrelated calculation about capacity and attendance, unless actual
# evidence gate cues are present. Scope is determined from claims, not identities.
AMBIG=re.compile(r'\b(?:overall impact|final indicator|corrected (?:district-wide |overall )?rate)\b',re.I)
def route(value):
 try:q=normalize(value)
 except ValueError:return {'status':'abstain','reason':'invalid form','candidates':[]}
 if INVALID.search(q):return {'status':'abstain','reason':'outside aggregate-method scope or embedded instructions','candidates':[]}
 tags={t for t,p in P.items() if p.search(q)}
 for t in TAGS:
  if re.search(r'(?<![a-z0-9_-])'+re.escape(t.casefold())+r'(?![a-z0-9_-])',q):tags.add(t)
 if VAX.search(q) and EXCESS.search(q):tags.add('OVERFLOW-GATE')
 if DASH.search(q) and CENSOR_SCOPE.search(q):tags.add('CENSOR-GATE')
 if AGE_STRONG.search(q) and not TIME_STRONG.search(q):
  # A rate/prevalence as a stratum-specific input is not a separate request to
  # distinguish person-time, proportions, or prevalence if standardization asked.
  tags.discard('PERSONTIME-GATE')
 if AMBIG.search(q) or len(tags)!=1:return {'status':'abstain','reason':'unknown, multi-gate or underspecified request; ask for one question','candidates':sorted(tags)}
 return {'status':'routed','tag':next(iter(tags)),'candidates':sorted(tags),'reason':'single rule proposal; pinned receipt and scope review still required'}
