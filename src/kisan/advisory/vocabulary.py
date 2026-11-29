"""Input aliases are lexical mappings, never biological entailments."""
import re
CROPS={'Wheat':['gandum','گندم'],'Rice':['chawal','dhan','چاول','دھان'],'Cotton':['kapas','کپاس'],'Tomato':['tamatar','ٹماٹر'],'Potato':['aloo','aalu','آلو']}
PHRASES={
 'yellow stripes':['yellow stripe','yellow stripes','peeli dhari','peeli dhariyan','peeli lakeer','peeli lakeerain','پیلی دھاریاں'],
 'scattered orange pustules':['scattered orange pustules','orange pustules','orange spots','orange powder'],
 'elongated reddish pustules':['elongated reddish pustules','red pustules on stem'],
 'leaf curling':['leaf curling','leaves curling','curled leaves','leaves are curling','patte mur','patte mur rahe hain','پتے مڑ رہے ہیں'],
 'thickened veins':['thickened veins','thick veins','vein thickening','moti ragein'],
 'leaf enations':['leaf enations','enations','leaf-like growths','growths under leaves'],
 'sudden wilting':['sudden wilting','suddenly wilt','achanak murjhana'],
 'root decay':['root decay','rotted roots','roots are rotting','jaron ka sarna','جڑوں کا سڑنا'],
 'angular dark lesions':['angular lesions','angular dark lesions','angular black spots'],
 'water-soaked streaks':['water-soaked streaks','water soaked streaks','wavy lesions','water-soaked stripes'],
 'bacterial ooze':['bacterial ooze','milky ooze','milky drops'],
 'seedling wilt':['seedling wilt','seedlings wilting','kresek'],
 'diamond-shaped lesions':['diamond-shaped lesions','diamond shaped spots','diamond lesions','diamond-shaped spots'],
 'neck lesions':['neck lesions','lesions below the panicle','neck rot'],
 'concentric rings':['concentric rings','target-like rings','target rings','gol daire','gol dairay'],
 'older leaves affected':['older leaves affected','older leaves','lower leaves','purane patte','neechay ke patte'],
 'brown leaf spots':['brown leaf spots','brown spots','dark brown spots','bhuray dhabbe','بھورے دھبے'],
 'yellow leaves':['yellow leaves','leaves yellow','leaves turning yellow','leaves turing yellow','leaves are turning yellow','yellowing leaves','patte peelay','peelay patte','پیلے پتے'],
 'holes in leaves':['holes in leaves','holes in the leaves','leaves with holes','yellow with holes','chewed holes'],
 'water-soaked blotches':['water-soaked blotches','water soaked blotches','wet brown patches','pani jaisay dhabbe'],
 'white growth underneath':['white growth underneath','white growth under leaves','white fuzz','neechay safed rooi'],
 'rapid spread':['rapid spread','spreading quickly','spreading rapidly','tezi se phail','تیزی سے پھیل'],
 'scabby fruit spots':['scabby fruit spots','scabby spots','fruit scabs'],
 'black stem base':['black stem base','inky black stem','black stem','tana kala'],
 'soft wet tuber rot':['soft wet tuber rot','soft rotting tubers','wet tuber rot'],
 'dark blossom-end patch':['dark blossom-end patch','black bottom on fruit','dark blossom end','fruit bottom black'],
 'papery fruit lesion':['papery fruit lesion','papery patch','thin papery tissue'],
 'leaf stippling':['leaf stippling','tiny pale specks','white yellow specks','patton par bareek nuqtay'],
 'fine webbing':['fine webbing','small webs','fine webs','bareek jaalay'],
 'stunted growth':['stunted growth','small plants','growth stopped','qad chota','barhna ruk'],
}
ROMAN={'yellow stripes':'peeli lakeerain','leaf curling':'patton ka murna','thickened veins':'moti ragein','brown leaf spots':'bhuray dhabbe','concentric rings':'gol dairay','older leaves affected':'purane patte mutasir','white growth underneath':'patton ke neechay safed rooi','water-soaked blotches':'pani jaisay dhabbe','yellow leaves':'peelay patte','rapid spread':'tezi se phailna','stunted growth':'barhna rukna'}
URDU={'yellow stripes':'پیلی دھاریاں','leaf curling':'پتوں کا مڑنا','brown leaf spots':'بھورے دھبے','yellow leaves':'پیلے پتے','concentric rings':'گول دائرے','older leaves affected':'پرانے پتے متاثر','white growth underneath':'پتوں کے نیچے سفید روئی','water-soaked blotches':'پانی جیسے دھبے','rapid spread':'تیزی سے پھیلنا','stunted growth':'بڑھوتری رکنا'}
def has(text,phrase):
 return re.search(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text.casefold()) is not None

def canonical(value):
 text=value.strip().casefold()
 return next((key for key,aliases in PHRASES.items() if text==key or text in aliases),text)

def observations(text):
 """Short local negation windows in both directions; conjunctions end the scope."""
 found={}
 for concept,aliases in PHRASES.items():
  for alias in sorted(set(aliases+[concept]),key=len,reverse=True):
   for match in re.finditer(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',text.casefold()):
    before=re.split(r'[,.;!?]|\b(?:but|and|lekin|aur)\b',text.casefold()[:match.start()])[-1]
    after=re.split(r'[,.;!?]|\b(?:but|and|lekin|aur)\b',text.casefold()[match.end():])[0]
    negative=bool(re.search(r'\b(?:no|not|without|nahi|nahin)\b(?:\s+\w+){0,3}\s*$',before) or re.match(r'\s+(?:(?:hain|hai|are|is)\s+)?(?:nahi|nahin|absent|not present)\b',after) or 'نہیں' in after[:18])
    uncertain=bool(re.search(r'(?:not sure|pata nahi|maloom nahi)(?:\s+\w+){0,3}\s*$',before) or re.match(r'\s+(?:ka )?(?:pata nahi|maloom nahi|not sure)',after))
    found[concept]='unknown' if uncertain else 'absent' if negative else 'present'
 return found

# Each displayed alias is also accepted as input.
ROMAN.update({'scattered orange pustules':'narangi rang ke danay','elongated reddish pustules':'tanay par lambay surkh danay','leaf enations':'patton ke neechay ubhar','sudden wilting':'achanak murjhana','angular dark lesions':'konay daar kaalay dhabbe','water-soaked streaks':'pani jaisi lakeerain','bacterial ooze':'doodhiya qatray','seedling wilt':'chotay podon ka murjhana','diamond-shaped lesions':'heeray jaisay dhabbe','neck lesions':'bali ke neechay dhabbe','scabby fruit spots':'phal par khurdaray dhabbe','black stem base':'tanay ki jar par kalapan','soft wet tuber rot':'aloo ka geela naram sarna','dark blossom-end patch':'phal ke nichlay siray par kala dhabba','papery fruit lesion':'phal par kaghaz jaisa dhabba','leaf stippling':'patton par bareek nuqtay','fine webbing':'bareek jaalay'})
URDU.update({'scattered orange pustules':'نارنجی دانے','elongated reddish pustules':'تنے پر لمبے سرخ دانے','thickened veins':'موٹی رگیں','leaf enations':'پتوں کے نیچے ابھار','sudden wilting':'اچانک مرجھانا','angular dark lesions':'کونے دار کالے دھبے','water-soaked streaks':'پانی جیسی لکیریں','bacterial ooze':'دودھیا قطرے','seedling wilt':'چھوٹے پودوں کا مرجھانا','diamond-shaped lesions':'ہیرے جیسے دھبے','neck lesions':'بالی کے نیچے دھبے','scabby fruit spots':'پھل پر کھردرے دھبے','black stem base':'تنے کی جڑ پر کالا پن','soft wet tuber rot':'آلو کا گیلا نرم سڑنا','dark blossom-end patch':'پھل کے نچلے سرے پر کالا دھبہ','papery fruit lesion':'پھل پر کاغذ جیسا دھبہ','leaf stippling':'پتوں پر باریک نقطے','fine webbing':'باریک جالے'})
for concept in PHRASES:
 for mapping in [ROMAN,URDU]:
  if concept in mapping and mapping[concept] not in PHRASES[concept]:PHRASES[concept].append(mapping[concept])

ROMAN_ALIASES=set(ROMAN.values())|{a for aliases in CROPS.values() for a in aliases}|{'peeli dhari','peeli dhariyan','peeli lakeer','peeli lakeerain','patte mur','patte mur rahe hain','moti ragein','achanak murjhana','gol daire','gol dairay','purane patte','neechay ke patte','bhuray dhabbe','patte peelay','peelay patte','pani jaisay dhabbe','neechay safed rooi','tezi se phail','qad chota','barhna ruk','tana kala','patton par bareek nuqtay','bareek jaalay','jaron ka sarna'}
