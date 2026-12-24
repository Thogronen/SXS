import os, sys
D=os.path.abspath(sys.argv[1]); ROOT='C:/Github/SXS'; sys.dont_write_bytecode=True
sys.path.insert(0,ROOT+'/sim_port'); sys.argv=['export_data.py','--scen']; os.chdir(ROOT)
import export_data as X
X.OUT=D; ids=[7002,21153,4101,4102,4103,4104,4800,4801,4805,4806,4807]
X.SCEN_STAGES={f'ev: {i}':i for i in ids}
X.main()
