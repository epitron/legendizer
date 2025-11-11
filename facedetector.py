from opencv.cv import *
from opencv.highgui import *

import pprint

#-------------------------------------------------------------------------------

def scan_image_for_faces(img, cascade, canny_pruning):
    #cdef int i, w, h
    #cdef CvRect *r
    #cdef CvSeq *faces
    #cdef CvMemStorage *storage

    print "Creating storage..."
    storage = cvCreateMemStorage()
    cvClearMemStorage( storage )

    print "Detecting faces..."

    """
    #cvHaarDetectObjects(CvArr image, CvHaarClassifierCascade cascade, CvMemStorage storage,
    #    double scale_factor=1.1, int min_neighbors=3,
    #    int flags=0, CvSize min_size=cvSize(0,0)) 


    #cvHaarDetectObjects_Shadow(CvArr const *,CvHaarClassifierCascade *,CvMemStorage *)
    """
    #args = [img, cascade, storage]
    #pprint.pprint(args)
    #faces = cvHaarDetectObjects( *args )

    faces = cvHaarDetectObjects( img, cascade, storage,
                                 1.1, 2, canny_pruning,
                                 cvSize(20, 20) )

    if faces:
        print "%d faces found..." % faces.total
        facelist = []
        for r in faces:
            facelist.append( (r.x, r.y, r.width, r.height) )

    return facelist


#-------------------------------------------------------------------------------

def detect_faces(filename, cascade_xmls=["haar-frontal.xml"], canny_pruning=0):
    #cdef IplImage *img
    #cdef CvHaarClassifierCascade *cascade
    facesets = []

    print "Loading image (%s)..." % filename
    img = cvLoadImage( filename, 1 )

    for cascade_xml in cascade_xmls:
        # Load the cascade from XML...
        print "Loading XML (%s)..." % cascade_xml

        cascade = cvLoadHaarClassifierCascade('haarcascade_frontalface_alt.xml', cvSize(1,1))
        #cascade = cvLoad( cascade_xml ) 
        if not cascade:
            raise Exception, "Error loading XML file (%s)" % cascade_xml
    
        # Scan the image...
        faces = scan_image_for_faces(img, cascade, canny_pruning)
        
        # Store this set of faces...
        facesets.append(faces)
        
        # Deallocate this classifier...
        cvReleaseHaarClassifierCascade( cascade )
    
    cvReleaseImage( img )
    
    return facesets

