"""A different character: ATK +15%, Speed -5%, no Fiery Star Trail / Light of Dawn / Lightning Chain, fewer charms."""
import sys; sys.path.insert(0,r"C:\Github\SXS\sim_fast")
import engine as E, search as S, copy
if __name__=="__main__":
    ch=E.default_character(); ch["sheet"]["Attack"]*=1.15; ch["sheet"]["Speed"]*=.95
    pool=[p for p in S.POOL if p not in ("Fiery Star Trail","Light of Dawn","Lightning Chain")]
    charm_pool=[c for c in S.ALL_CHARMS if c not in ("Raging Wildfire","Void Bubble")]
    eng=E.Engine(ch,workers=14)
    S.show(S.recommend(engine=eng,pool=pool,charm_pool=charm_pool,mode="quick"))
    S.show(S.recommend(engine=eng,pool=pool,charm_pool=charm_pool,mode="fast"))
