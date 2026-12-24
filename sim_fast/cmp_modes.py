import sys; sys.path.insert(0,r"C:\Github\SXS\sim_fast")
import engine as E, search as S
if __name__=="__main__":
    eng=E.Engine(workers=14)
    for m in ("quick","fast","thorough"):
        r=S.recommend(engine=eng,mode=m); S.show(r)
