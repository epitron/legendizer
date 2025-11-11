#---------------------------------------------------------------------
# Region Class...
#---------------------------------------------------------------------

from Global import *

class Region:
    """
    A single detected region in the image (hopefully containing a face).
    """
    
    def __init__(self, rect=None, name=''):
        """
        Initialize the object. Allows an empty name and no rectangle.
        """
        if rect:
            self.set_rect(rect)

        self.name = name
    
    def set_rect(self, (x,y,w,h)):
        """
        Update the rect object and compute some cached values.
        """
        self.rect = (x,y,w,h)
        self.centerx = x+(w/2)
        self.centery = y+(h/2)
    
    def slice_filename(self):
        """
        Return the name of this rectangle's slice file.
        """
        return "slice-(%d,%d,%d,%d).jpg" % self.rect

    def js_AddRegion_string(self):
        """
        Generate the JavaScript command which displays this region on
        the "verify_faces" page.
        """
        x,y,w,h = self.rect
        return 'AddRegion(%d, %d, %d, %d, "%s");' % (x,y,w,h,escape_string(self.name))

    def __repr__(self):
        """
        A string-representation of this object (incase it ever gets printed)
        """
        return "<Region rect=%s, name='%s'>" % (self.rect, self.name)

#---------------------------------------------------------------------
# PhotoRegions Container Class...
#---------------------------------------------------------------------

class PhotoRegions:
    """
    A container class which holds:
        * The photo that will have a legend created for it
        * All of the detected face regions
        * All of the user-verified regions plus names
        
    It is responsible for doing the face-detection, caching the results,
    loading cached regions from disk, and slicing the faces out of the regions.
    """

    def __init__(self, photo):
        """
        Setup lots of paths and lists and stuff.
        """
        # init region lists
        self.userregions = []
        self.detectedregions = []

        # verify that the image exists and is in the right directory
        self.photopath = normalize_path(photo)
        
        # set other handy pointers to the photo
        self.photourl = normalize_path(photo, url=True)
        self.photodir, self.photo = os.path.split(self.photopath)
        
        # get the image size
        self.photosize = Image.open(self.photopath).size

        # set the names of the storage files (for storing regions)
        self.detectionfile = self.photopath + '.detectedfaces'
        self.userfile = self.photopath + '.userfaces'

        # load the regions from disk (if they don't exist, run the detector)
        self.init_photo_regions()
        
        # initialize the slice directory (for cut-outs of people's faces)
        self.slicedir = self.photopath + "-slices"
        self.slicedirurl = self.photourl + "-slices"
        if not os.path.exists(self.slicedir):
            os.mkdir(self.slicedir)

    #-----------------------------------------------------------------

    def init_photo_regions(self):
        """
        Load regions from disk, or detect them if they don't exist.
        """
        # if the user has saved a set of regions, load this set...
        if os.path.exists(self.userfile):
            self.userregions = Pickle.load(open(self.userfile, 'rb'))

        # if the detector has already scanned this image, load the regions...
        if os.path.exists(self.detectionfile):
            self.detectedregions = Pickle.load(open(self.detectionfile , 'rb'))

        # otherwise, detect the faces...
        else:
            rects = merge_list_of_lists(opencv_haar.detect_faces(self.photopath, cascade_xmls=xmls, canny_pruning=1))
            self.detectedregions = [ Region(rect) for rect in rects ]
            Pickle.dump(self.detectedregions, open(self.detectionfile, 'wb'), 2)
        
    #-----------------------------------------------------------------

    def best_regions(self):
        """
        Get the most useful set of regions available.
        """
        return self.userregions or self.detectedregions

    #-----------------------------------------------------------------

    def update_userregions(self, regions, overwrite=True):
        """
        Update the user-validated regions and save them to disk.
        """
        if not overwrite and os.path.exists(self.userfile):
            raise Exception, 'Error: Cannot overwrite existing userregions file (%s)' % self.photo
        self.userregions = regions
        Pickle.dump(regions, open(self.userfile, 'wb'), 2)
    
    #-----------------------------------------------------------------

    def make_slices(self):
        """
        Cut all of the faces out of the image and save them to a directory
        called <photoname>-slices
        """
        regions = self.best_regions()
        
        topshift = 0.3
        bottomshift = 0.4
        horizshift = 0.4
        
        img = Image.open(self.photopath)
        print "image info", img.format, img.size
        for region in regions:
            slicepath = os.path.join(self.slicedir, region.slice_filename())
            if not os.path.exists(slicepath):
                print "cropping:", region.rect
                x,y,w,h = region.rect
                nx1 = max(0, x - w*horizshift)
                nx2 = min(img.size[0], (x+w) + w*horizshift)
                ny1 = max(0, y - h * topshift)
                ny2 = min(img.size[1], (y+h) + h*bottomshift)
                cropped = img.crop( (nx1, ny1, nx2, ny2) )
                cropped.load()
                cropped.save(slicepath)
            else:
                print "already saved:", region.rect
        del img

