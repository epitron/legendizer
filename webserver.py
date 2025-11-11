import sys
sys.path.append("lib")

if len(sys.argv) > 1:
    if sys.argv[1] == '-a':
        import autoreload
        autoreload.run()

# CherryPy imports
from cherrypy import cpg
import Legendizifier

if __name__ == '__main__':
    cpg.root = Legendizifier.Legendizifier()
    cpg.config.update(file='webserver.conf')
    cpg.server.start()
 
