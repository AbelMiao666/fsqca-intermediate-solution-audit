"""Single pass exact counts. Same bit mask interface as bench.dp."""
from math import comb

def vector_dp(A,p,H,V,h):
    """A[j] covers positive rows; H[j] admits, V[j] spans reachable remainders.
    Bit i denotes row i. Return (minimum size, count, [(E,GA,GB), ...]).
    One fixed complex cover, distinct PI columns, minimum cardinality only.
    """
    n=len(A)
    if min(p,h)<0 or len(H)!=n or len(V)!=n:
        raise ValueError("bad dimensions")
    full=(1<<p)-1
    # At most C(n,k) tied subsets of size k, k <= p. Rounded up
    # to whole bytes so independent counters never carry into a neighbour.
    width=(comb(n,min(p,n//2)).bit_length()+7)//8
    lane=(1<<(8*width))-1
    def pack(mask):
        return int.from_bytes(b''.join(one if mask>>i&1 else zero for i in range(h)),'little')
    one=lane.to_bytes(width,'little')
    zero=bytes(width)
    unit=((1<<(8*width*h))-1)//lane
    # Store counts of NOT being admitted and NOT being in the boundary.
    # Selecting a PI zeroes those lanes it covers. Other lanes stay intact.
    states={0:(0,1,unit,unit)}
    for a,e,b in zip(A,H,V):
        if a<0 or a>full or e<0 or b<0 or b.bit_length()>h or e&~b:
            raise ValueError("invalid PI column")
        if not a: continue
        em,bm=~pack(e),~pack(b)
        nxt=states.copy()
        for u,(cost,k,x,y) in states.items():
            t=u|a
            if t==u:continue
            old=nxt.get(t)
            c=cost+1
            if old is None or c<old[0]:
                nxt[t]=(c,k,x&em,y&bm)
            elif c==old[0]:
                nxt[t]=(c,k+old[1],(x&em)+old[2],(y&bm)+old[3])
        states=nxt
    if full not in states: raise ValueError("positive rows not coverable")
    tau,K,x,y=states[full]
    def unpack(z):
        raw=z.to_bytes(width*h,'little')
        return (int.from_bytes(raw[i:i+width],'little') for i in range(0,len(raw),width))
    return tau,K,[(K-a,a-b,b) for a,b in zip(unpack(x),unpack(y))]
