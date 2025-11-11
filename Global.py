import os, urllib
from PIL import Image
import cPickle as Pickle
#from facedetector import opencv_haar
import facedetector

#------------------------------------------------------------------------------
# Global Defines...
#------------------------------------------------------------------------------

IMAGE_MIMETYPES = {
                'image/png': 'png',
                'image/jpeg': 'jpg',
                #'image/gif': 'gif',
            }

IMAGE_EXTENSIONS = IMAGE_MIMETYPES.values()


# Trained Haar-cascade cassifiers to use to detect faces

xmls = [
##            "haarcascade_upperbody.xml",
##            "haarcascade_frontalface_default.xml",
            "haarcascade_frontalface_alt.xml", # THE WINNER!!!
##            "haarcascade_frontalface_alt_tree.xml",
##            "haarcascade_frontalface_alt2.xml",
##            "haarcascade_profileface.xml",
       ]

# prepend the path to them
#xmls = [ ("haarcascades/"+xml) for xml in xmls ]

# the universal path to photos
photopath = 'photos/'


#---------------------------------------------------------------------
# Utility functions...
#---------------------------------------------------------------------

def normalize_path(photo, url=False, shouldExist=True):
    """
    A big fat function that makes sure that the name of the photo
    which gets passed around throughout the application can't accidentally 
    give people access to stuff that isn't the photo.
    """
    normedpath = os.path.abspath(photopath)
    normedphoto = os.path.abspath(os.path.join(photopath,photo))
    path, filename = os.path.split(normedphoto)
    if path == normedpath:
        if shouldExist and not os.path.exists(normedphoto):
            raise Exception, "Error: Photo does not exist (%s)" % photo
        elif not shouldExist and os.path.exists(normedphoto):
            raise Exception, "Error: Photo already exists (%s)" % photo
        else:
            if url:
                return urllib.quote(os.path.join('/'+photopath, filename))
            else:
                return os.path.join(photopath, filename)
    else:
        raise Exception, "Error: Invalid path (%s)." % photo


def merge_list_of_lists(ls):
    """
    Take a list of lists, and make it a list of not-lists.
    """
    output = []
    for l in ls:
        output.extend(l)
    return output

def escape_string(s):
    """
    HTMLify a string.
    """
    return s.replace('"','&quot;')

 
