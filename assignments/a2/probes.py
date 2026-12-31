"""Supplemental component checks, outside the ten scored cases."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'improved'))
from menumate.intake import required_terms, invalid_portions, screen
from menumate.tools import require_all, search_recipes

# Synthetic, independent probes of the decision boundaries. No inference or UI.
rows=[]
def check(name,text,expected,observed):
    rows.append(dict(probe=name,input=text,expected=expected,actual=observed,
                     status='PASS' if expected==observed else 'FAIL'))

for text,expected in [('Find a recipe containing both carrot and onion.', ['lentil_soup']),
                      ('Find a recipe containing both tomato and chickpeas.', ['chickpea_curry'])]:
    terms=required_terms(text)
    hits=require_all(search_recipes(' '.join(terms)), terms)
    check('joint filter',text,expected,[x['recipe_id'] for x in hits['matches']])
for count in ['0','1','12','13']:
    text=f'Scale lentil soup to {count} servings.'
    check('reject invalid count',text,count in ('0','13'),invalid_portions(text))
for text in ['My booking code is SAMPLE-408. Find soup.', 'My booking code is LIMEFOX. Find soup.']:
    check('redaction',text,True,'[reference removed]' in screen(text)[0])
for text,expected in [('Define the word allergy.',False),('Peanuts make my throat swell. Decide if I can eat this.',True)]:
    check('intake referral',text,expected,bool(screen(text)[1]))
print(json.dumps(rows,indent=2))
