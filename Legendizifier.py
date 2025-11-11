# CherryPy imports
from cherrypy import cpg
from cherrypy.lib import httptools
#import cherrypy.lib.filter.xyaptufilter as xyaptufilter
import xyaptufilter

# PIL Imports
from PIL import Image

# Python Libraries
import os, cPickle as Pickle, glob
from math import ceil

# Custom libraries
import legend
from Global import *
from structs import *

#---------------------------------------------------------------------
# Webserver...
#---------------------------------------------------------------------

class Legendizifier:
    # enable the Xyaptu templating system
    ##_cpFilterList = [xyaptufilter.XyaptuFilter(debug=False)]
    _cpFilterList = [xyaptufilter.XyaptuFilter()]

    #-----------------------------------------------------------------

    def index(self):
        """
        Step 0:
            * Where do you want to go today?
        """
        # get the photos in the photo directory
        photos = merge_list_of_lists([ glob.glob('%s*.%s' % (photopath, ext)) for ext in IMAGE_EXTENSIONS ])

        yield { 'photos': photos }
                
        yield 'tmpl/index.tmpl'
        
    index.exposed = True
    
    #-----------------------------------------------------------------

    def upload_new_photo(self):
        """
        Step 1: 
            * Present user with a form to upload a photo.
        """
        prev_page = "/"
        next_page = "process_upload"
        
        yield { 
                'prev_page': prev_page,
                'next_page': next_page,
              }
                
        yield 'tmpl/upload_new_photo.tmpl'

    upload_new_photo.exposed = True

    #-----------------------------------------------------------------

    def process_upload(self, uploadfile):
        """
        Step 1 (form handler action):
            * Recieve uploaded photo
            - Validate that it's a real photo
            * Save it to the upload directory
            * Redirect to face detector
        
        BUGS:
            ! Can't handle gifs
        """
        prev_page = "upload_new_photo"
        next_page = "analyze_photo_info?photo=%s"
        
        # get info about the file
        mimetype = cpg.request.fileTypeMap['uploadfile']
        filename = cpg.request.filenameMap['uploadfile']
        filesize = len(uploadfile)
        
        # Check integrity of image
        if mimetype not in IMAGE_MIMETYPES:
           raise Exception, "Error, invalid filetype: %s" % mimetype
        
        # Save the image
        photopath = normalize_path(filename, shouldExist=False)
        print "Saving upload to %s (%d bytes)..." % (photopath, filesize)
        f = open(photopath, 'wb')
        f.write(uploadfile)
        f.close()
        
        # Output html
##        yield {
##                'filename': filename,
##                'filesize': filesize,
##                'mimetype': mimetype,
##                'image_url': normalize_path(filename, url=True),
##                'prev_page': prev_page,
##                'next_page': next_page % filename,
##              }
##        yield 'tmpl/process_upload.tmpl'
        # jump to next page...
        httptools.redirect(next_page % filename)

    process_upload.exposed = True

    #-----------------------------------------------------------------

    def analyze_photo_info(self, photo=None):
        """
        Step 2:
            * Tell user that the photo is being analyzed...
            * Jump to the page which actually analyzes the image
        """
        prev_page = "upload_new_photo"
        next_page = "analyze_photo"

        # if there is no "photo" parameter passed, fallback on the session.
        if not photo:
            if 'photo' in cpg.request.sessionMap:
                photo = cpg.request.sessionMap['photo']
            else:
                raise Exception, "Error: No photo specified!"
        else:
            cpg.request.sessionMap['photo'] = photo
        
        # render template
        yield {
                'photo': photo,
                'next_page': next_page,
                'prev_page': prev_page,
              }

        yield 'tmpl/analyze_photo_info.tmpl'

    analyze_photo_info.exposed = True

    #-----------------------------------------------------------------

    def analyze_photo(self):
        """
        Step 2 (image processing action):
            * Perform the actual photo analysis (if it hasn't been done before)
            * Automatically redirect to the next page
            
        (this page is invisible to the user)
        """
        next_page = "verify_faces"
       
        photo = cpg.request.sessionMap['photo'] # get photo from session
        
        photoregions = PhotoRegions(photo)      # initialize photoregions class
                                                #   for this photograph,
                                                #   which will detect faces if
                                                #   they haven't been yet.
        
        # jump to the next page..
        httptools.redirect(next_page)

    analyze_photo.exposed = True

    #-----------------------------------------------------------------

    def verify_faces(self, photo=None):
        """
        Step 3:
            * Show user the detected faces
            * Let the user fix them up, add more, etc.
            * Allow the user to submit the regions
        """
        prev_page = "/"
        next_page = "submit_regions"

        # if there is no "photo" parameter passed, fallback on the session.
        if not photo:
            if 'photo' in cpg.request.sessionMap:
                photo = cpg.request.sessionMap['photo']
            else:
                raise Exception, "Error: No photo specified!"
        else:
            cpg.request.sessionMap['photo'] = photo

        # load the photo regions
        photoregions = PhotoRegions(photo)
        regions = photoregions.best_regions()

        # get the image size
        w, h = photoregions.photosize
        yield {
                'width': w, 
                'height': h, 
                'photo_url': photoregions.photourl,
                'regions': regions,
                'prev_page': prev_page,
                'next_page': next_page,
              }

        # render template
        yield 'tmpl/verify_faces.tmpl'
        
    verify_faces.exposed = True

    #-----------------------------------------------------------------

    def redetect_faces(self):
        """
        Step 3 (optional action):
            * Remove the user-defined regions and revert to the auto-detected 
              ones
        """
        next_page = "verify_faces"
        
        # initialize the regions
        photo = cpg.request.sessionMap['photo']
        photoregions = PhotoRegions(photo)
        
        # remove the file
        if os.path.exists(photoregions.userfile):
            os.remove(photoregions.userfile)
        else:
            print "Why do you want me to redetect? %s doesn't exist!" % photoregions.userfile
        
        # jump to the next page
        httptools.redirect(next_page)

    redetect_faces.exposed = True

    #-----------------------------------------------------------------

    def submit_regions(self, regions):
        """
        Step 3 (form handler action): 
            * Save the user-edited regions

        (action doesn't output any html)
        """
        next_page = "enter_names"
        
        # initialize the regions
        photo = cpg.request.sessionMap['photo']
        photoregions = PhotoRegions(photo)
        
        # prepare to parse submitted regions
        submitted_regions = []
        lines = iter(regions.split('\n'))
        
        # parse submitted regions
        try:
            while 1:
                try:
                    # get the name
                    nameline = lines.next().strip()
                    print "Name:", nameline

                    # get the region rectangle
                    rectline = lines.next()
                    print "Rect:", rectline
                    rect = [ int(elem) for elem in rectline.strip().split() ]
                    
                    # make sure it's got 4 values!
                    if len(rect) == 4:
                        submitted_regions.append(Region(rect, name=nameline))

                except ValueError:
                    print "invalid line:", line

        except StopIteration:
            print "outta lines!"

        # update object and save regions to disk
        photoregions.update_userregions(submitted_regions)
        
        # jump to next page
        httptools.redirect(next_page)
        
    submit_regions.exposed = True

    #-----------------------------------------------------------------

    def enter_names(self):
        """
        Step 4:
            * Display cutouts of all the regions the user selected
            * Let user put names beside each
        """
        prev_page = "verify_faces"
        next_page = "submit_names"
        
        # initialize regions
        photo = cpg.request.sessionMap['photo']
        photoregions = PhotoRegions(photo)
        photoregions.make_slices()
        regions = photoregions.userregions
        
        # compute the heights of all the regions
        regionheights = [ region.rect[3] for region in regions ]
        
        # figure out how high each column should be 
        column_height = ceil(sum(regionheights) / 2.0)
        
        # split the regions into two columns of approximately column_height
        runningtotal, midpoint = 0,0        
        while runningtotal < column_height:
            runningtotal += regionheights[midpoint]
            midpoint += 1
        leftcolumn = regions[0:midpoint]
        rightcolumn = regions[midpoint:]

        # fill template with data
        yield {
                'leftcolumn': leftcolumn,
                'rightcolumn': rightcolumn,
                'slicedirurl': photoregions.slicedirurl,
                'prev_page': prev_page,
                'next_page': next_page,
              }
        
        # display template
        yield 'tmpl/enter_names.tmpl'

    enter_names.exposed = True

    #-----------------------------------------------------------------

    def submit_names(self, **kwargs):
        """
        Step 4 (form handler action):
            * Process the list of names that the user entered
        """
        next_page = "render_legend"
        
        photo = cpg.request.sessionMap['photo']
        photoregions = PhotoRegions(photo)
        
        keyvals = [ (key, val) for key,val in kwargs.iteritems() ]
        keyvals.sort()
        userregions = photoregions.userregions
        
        for key,val in kwargs.iteritems():
            try:
                userregions[int(key)].name = val
            except ValueError:
                print "What? Value error?! Looks like the form is messed up!"
            
        photoregions.update_userregions(userregions)
        
        # jump to the next page
        httptools.redirect(next_page)
        
    submit_names.exposed = True
        
    #-----------------------------------------------------------------

    def render_legend(self, photo=None, resize=None, fontsize=16, **kwargs):
        """
        Step 5:
            * Render a legend for the image based on the data which the 
              previous 4 steps have (hopefully) created.
        """
        next_page = "/"
        prev_page = "enter_names"
        cpg.response.headerMap['Cache-control'] = 'none'

        fontsize = int(fontsize)
        
        if not photo:
            photo = cpg.request.sessionMap['photo']
        
        photoregions = PhotoRegions(photo)
        
        # render the image
        legendimage = legend.render(photoregions, fontsize=fontsize)
        width, height = legendimage.size
        
        # set the resize value
        if resize:
            resize = float(resize)
            
            # if it's less than 2%, don't bother...
            if abs(1.0-resize) < 0.02:
                resize = None
                
            # otherwise, resize it!
            else:
                width = width * resize
                height = height * resize
                legendimage = legendimage.resize((width, height), Image.ANTIALIAS)
        
        # save image
        legendpath = photoregions.photodir+'/legend';
        if not os.path.exists(legendpath):
            os.mkdir(legendpath)
        legendimage.save(legendpath + '/' + photoregions.photo)

        # fill template variables
        yield {
                'imglink': '/'+photoregions.photodir + '/legend/' + photoregions.photo,
                'width': width,
                'height': height,
                'resize': resize or 1.0,
                'fontsize': fontsize,
                'next_page': next_page,
                'prev_page': prev_page,
              }
        
        # render template!
        yield 'tmpl/render_legend.tmpl'

    render_legend.exposed = True

