"""Conservative equivalent cardinal groups; exact timestamps only for observed spans."""
import re
from difflib import SequenceMatcher
SMALL=dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),range(20)))
TENS=dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(),range(20,100,10)))

def groups(words,norm):
    out=[];i=0
    while i<len(words):
        raw=words[i].strip(".,!?;:()")
        parts=raw.casefold().split("-")
        if re.fullmatch(r"\d+",raw):
            out.append((("number",int(raw)),i,i+1));i+=1;continue
        if len(parts)==2 and parts[0] in TENS and parts[1] in SMALL and 0<SMALL[parts[1]]<10:
            out.append((("number",TENS[parts[0]]+SMALL[parts[1]]),i,i+1));i+=1;continue
        w=raw.casefold()
        if w in TENS:
            nxt=words[i+1].strip(".,!?;:()").casefold() if i+1<len(words) else ""
            n=SMALL.get(nxt,0)
            if 0<n<10:out.append((("number",TENS[w]+n),i,i+2));i+=2;continue
            out.append((("number",TENS[w]),i,i+1))
        elif w in SMALL:out.append((("number",SMALL[w]),i,i+1))
        else:out.append((("word",raw if any(c in raw for c in ".%") else norm(words[i])),i,i+1))
        i+=1
    return out

def observed(script,heard,norm):
    a=groups(script,norm);b=groups([x[0] for x in heard],norm)
    times={};statuses={}
    for block in SequenceMatcher(None,[x[0] for x in a],[x[0] for x in b],autojunk=False).get_matching_blocks():
        for k in range(block.size):
            _,i,j=a[block.a+k];_,x,y=b[block.b+k]
            lo,hi=heard[x][1],heard[y-1][2]
            if j-i==y-x and [norm(w) for w in script[i:j]]==[norm(h[0]) for h in heard[x:y]]:
                for l in range(j-i):times[i+l]=heard[x+l][1:];statuses[i+l]="matched"
            else:
                for l in range(j-i):
                    times[i+l]=(lo+(hi-lo)*l/(j-i),lo+(hi-lo)*(l+1)/(j-i));statuses[i+l]="normalized"
    return times,statuses
