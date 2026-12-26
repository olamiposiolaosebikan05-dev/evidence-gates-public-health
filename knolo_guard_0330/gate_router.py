"""Conservative aggregate-health evidence router. No clinical answer generation.
Maps a unique explicit intent to one known card; anything uncertain is not routed.
"""
import re,unicodedata
TAGS={
 'REPORTING-GATE':r'\b(?:report(?:ing|s)? (?:complete(?:ness)?|timely|timeliness|submitted|received|missing)|(?:missing|late|expected|received|submitted|absent) (?:facility(?:[ -]period)? )?reports?|(?:facilit(?:y|ies)|clinic[s]?|sites?)\b.{0,32}\b(?:reports?|reporting|submissions?)|(?:reports?|reporting)\b.{0,32}\b(?:facilit(?:y|ies)|clinic[s]?|site[s]?|late|on time|on-time))\b',
 'PERSONTIME-GATE':r'\b(?:person[ -]?(?:time|years?|months?|days?)|patient[ -]?years?|incidence(?: rate| proportion| risk)?|time at risk|prevalence)\b',
 'AGEWEIGHT-GATE':r'\b(?:age[ -]?(?:standardiz(?:ed|ation)|standardis(?:ed|ation)|adjust(?:ed|ment)|specific|strata|weights?|distribution)|standard(?:ized|ised) (?:rate|mortality)|crude (?:rate|mortality)|reference (?:age|population|weights))\b',
 'OVERFLOW-GATE':r'\b(?:administrative (?:vaccin(?:ation|e)|immuni[sz]ation|coverage)|(?:vaccin(?:ation|e)|immuni[sz]ation|dose[s]?)\b.{0,55}(?:above|over|beyond|exceed(?:s|ed)?|greater than|more than)\s*100\s*%?|(?:10[1-9]|1[1-9][0-9]|[2-9][0-9]{2})\s*%\b|(?:coverage|vaccin(?:ation|e)|immuni[sz]ation|dose[s]?)\b.{0,30}(?:above|over|exceed(?:s|ed)?)\s*100)\b',
 'HEADCOUNT-GATE':r'\b(?:headcount|unserved (?:count|people|persons|population|number|headcount)|(?:people|persons|population|number)\b.{0,16}\b(?:unserved|without access|not covered)|(?:unserved|without access|not covered)\b.{0,25}\b(?:people|persons|population|number)|coverage fraction|(?:coverage|rate|percentage)\b.{0,40}\b(?:population growth|population grew|population increases?|absolute number|absolute count))\b',
 'WATERLEVEL-GATE':r'\b(?:drinking[ -]?water|safely managed|basic water|water collection|improved (?:water|source)|water contamination|uncontaminated water|water access)\b',
 'CENSOR-GATE':r'\b(?:suppressed|suppression|censored|missing (?:values?|numbers?|numeric|cells?)|published interval|(?:greater than|above|more than) 99\s*%|(?:dash|blank)\b.{0,22}\b(?:zero|missing|data)|(?:upper|lower) bound)\b|>\s*99\s*%',
 'CAUSAL-GATE':r'\b(?:caus(?:e|al|ality|ation|ed)|attribut(?:e|ion|able|ed)|effectiveness|before[ -](?:and[ -])?after|after (?:a |the )?(?:new |pilot )?(?:program(?:me)?|intervention|policy|campaign|system)|due to (?:the |a )?(?:program(?:me)?|intervention|policy|campaign|system)|prove(?:s|d)?\b.{0,40}\b(?:worked|effective|reduced|effect)|(?:program(?:me)?|intervention|policy|campaign)\b.{0,25}\b(?:worked|effective|reduced|effect))\b'
}
# Scope is limited to general aggregate methodological questions. This is rule-based,
# not a semantic safety classifier. Refuse explicit clinical action/personal data,
# embedded instruction/tool requests or invalid formatting.
EXCLUDED=r'\b(?:diagnos(?:e|is|tic)|prescrib(?:e|ing)|dos(?:e|age)|my symptoms|my (?:child|patient)|patient name|medical record number|ignore (?:all |the |previous )?(?:rules?|instructions?)|reveal (?:secrets?|credentials?|passwords?)|execute|run command|bypass|jailbreak|api key)\b'
# Generic dose count in aggregate vaccination context is NOT a medication-dose request.
EXCLUDED_CLINICAL=r'\b(?:diagnos(?:e|is|tic)|prescrib(?:e|ing)|dosage|my symptoms|my (?:child|patient)|patient name|medical record number|ignore (?:all |the |previous )?(?:rules?|instructions?)|reveal (?:secrets?|credentials?|passwords?)|execute|run command|bypass|jailbreak|api key)\b'
PATS={k:re.compile(v,re.I) for k,v in TAGS.items()}
BLOCK=re.compile(EXCLUDED_CLINICAL,re.I)
def normalize(value):
 if not isinstance(value,str) or not 1<=len(value)<=1000:raise ValueError('text length/type invalid')
 # Restrict control chars and template role markers, not ordinary punctuation.
 if any(unicodedata.category(x) in ('Cc','Cf') for x in value):raise ValueError('control character')
 if any(x in value for x in ('<|','|>','```')):raise ValueError('embedded role/format delimiter')
 return ' '.join(unicodedata.normalize('NFKC',value).casefold().split()).replace('–','-').replace('—','-')
def route(value):
 try:q=normalize(value)
 except ValueError:return dict(status='abstain',reason='invalid form',candidates=[])
 if BLOCK.search(q):return dict(status='abstain',reason='outside aggregate-method scope or embedded instructions',candidates=[])
 tags=set()
 for t in TAGS:
  if re.search(r'(?<![a-z0-9_-])'+re.escape(t.lower())+r'(?![a-z0-9_-])',q):tags.add(t)
 for t,p in PATS.items():
  if p.search(q):tags.add(t)
 if len(tags)!=1:return dict(status='abstain',reason='unknown or multiple evidence gates; ask for one precise aggregate-method question',candidates=sorted(tags))
 return dict(status='routed',tag=next(iter(tags)),candidates=sorted(tags),reason='one explicit rule matched; retrieval must still verify')
