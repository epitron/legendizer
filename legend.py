# PIL Imports
from PIL import Image, ImageFilter, ImageDraw, ImageFont, ImageOps, ImageChops, ImageColor
from math import floor, ceil

#-------------------------------------------------------------------------------
# Image Convolution Kernels
#-------------------------------------------------------------------------------

# Sobel X and Y derivatives

SOBEL_X_MATRIX = [ -1.0,0.0,1.0,
                   -2.0,0.0,2.0,
                   -1.0,0.0,1.0, ]

SOBEL_Y_MATRIX = [ 1.0, 2.0, 1.0,
                   0.0, 0.0, 0.0,
                  -1.0,-2.0,-1.0, ]

SOBEL_X_KERNEL = ImageFilter.Kernel((3,3), SOBEL_X_MATRIX, scale=1.0)
SOBEL_Y_KERNEL = ImageFilter.Kernel((3,3), SOBEL_Y_MATRIX, scale=1.0)


# 5x5 Gaussian Blur (with slight gamma correction due to "scale" parameter 
#                    in the kernel function being less than the sum of the 
#                    elements in the matrix)

GAUSSIAN_5x5_MATRIX = [ 2.0, 4.0, 5.0, 4.0, 2.0,
                        4.0, 9.0,12.0, 9.0, 4.0,
                        5.0,12.0,15.0,12.0, 5.0,
                        4.0, 9.0,12.0, 9.0, 4.0,
                        2.0, 4.0, 5.0, 4.0, 2.0, ]
                      
GAUSSIAN_KERNEL = ImageFilter.Kernel((5,5), GAUSSIAN_5x5_MATRIX, scale=115.0)


# A filter which expands objects from the edge outwards
EXPAND_MATRIX = [ 0, 1, 1, 1, 0,
                  1, 1, 1, 1, 1,
                  1, 1, 0, 1, 1,
                  1, 1, 1, 1, 1,
                  0, 1, 1, 1, 0, ]
                  
EXPAND = ImageFilter.Kernel((5,5), EXPAND_MATRIX, scale=1)

#-------------------------------------------------------------------------------
# Class(es)
#-------------------------------------------------------------------------------

def region_compare_x(a, b):
    return cmp(a.centerx, b.centerx)

def region_compare_y(a, b):
    return cmp(a.centery, b.centery)

class Cluster:
    def __init__(self, regions=None):
        if not regions:
            raise Exception, "uh, we need regions dood."
        
        self.regions = regions
        self.size = len(regions)
        self.total = sum([region.centery for region in regions])
        self.centroid = float(self.total) / self.size

    def merge(self, other):
        self.regions.extend(other.regions)
        self.size += other.size
        self.total += other.total
        self.centroid = float(self.total) / self.size

    def xsort(self):
        self.regions.sort(region_compare_x)

    def __cmp__(self, other):
        return cmp(self.centroid, other.centroid)
    
#-------------------------------------------------------------------------------
# Utility Functions
#-------------------------------------------------------------------------------

def rowify_regions(regions, thresh=30, extra_cleanup_step=False):
    '''
    Agglomerative Clustering:
    1. Compare all pairs of groups and mark the pair that is closest.
    2. The distance between this closest pair of groups is compared to 
       the threshold value.
       * If the distance btween this closest pair is less than the threshold 
         distance, these groups become linked and are merged into a single 
         group. Return to Step 1 to continue the clustering.
       * If the distance between the closest pair is greater than the 
         threshold, the clustering stops.
    '''

    def cluster_distance(a, b):
        return abs(a.centroid - b.centroid)

    regions.sort(lambda a,b: cmp(a.rect[3], b.rect[3]))
    median = regions[int(floor(len(regions)/2.0))]
    thresh = median.rect[3] * 1.2

    # put every region in a new cluster
    clusters = [ Cluster([region]) for region in regions ]
    
    # sort the clusters (by y-centroid)
    clusters.sort()
    
    # merge-algorithm
    while 1:
        # number of clusters
        n = len(clusters)

        # stop merging if there's only one cluster left
        if n == 1:
            break
        
        # find the smallest distsance between two clusters. this is easy because
        #  they are sorted by y-centroid -- all we have to do is iterate through
        #  the list and find the smallest gap between neighbouring clusters.
        min_dist = cluster_distance(clusters[0], clusters[1])
        min_index = 0
        for i in range(1, n-1):
            dist = cluster_distance(clusters[i], clusters[i+1])
            if dist < min_dist:
                min_dist = dist
                min_index = i
        
        # if there are no clusters closer than the threshold, we're done merging...
        if min_dist > thresh:
            break
        
        # otherwise, merge the two clusters.
        else:
            # remove this item from the list, shifting everything down one...
            cluster = clusters.pop(min_index)   
            # merge the cluster with what used to be its neighbour
            clusters[min_index].merge(cluster)  
    
    # sort the regions in each cluster by x-coordinate
    for cluster in clusters:
        cluster.xsort()

    #---------------------------------------------------------------------------
    if extra_cleanup_step:
            
        def cluster_x_distance(c1, c2):
            l1 = c1.regions[0]
            r1 = c1.regions[-1]
            l2 = c2.regions[0]
            r2 = c2.regions[-1]
            
            # [ l1 . . . . r1 ]  [ l2 . . . . r2 ]
            dist1 = l2.centerx - r1.centerx
        
            # [ l2 . . . . r2 ]  [ l1 . . . . r1 ]
            dist2 = l2.centerx - r1.centerx
            
            if dist1 < 0 and dist2 < 0:
                return None
            else:
                mindist = min(dist1, dist2)
                if mindist < 0:
                    return max(dist1, dist2)
                else:
                    return mindist
            
    
        # merge any clusters smaller than _minsize_ with the closest cluster
        #  above or below
        minsize = 3
        i = 0
        while i < len(clusters):
            cluster = clusters[i]
            if cluster.size <= minsize:
        
                # find distance to closest cluster above (within some x threshhold)
                if i > 0:
                    dist1 = cluster_x_distance(cluster, clusters[i-1])
                else:
                    dist1 = None
                    
                # find distance to closest cluster below (within some x threshhold)
                if i < len(clusters)-1:
                    dist2 = cluster_x_distance(cluster, clusters[i+1])
                else:
                    dist2 = None
                    
                # merge left
                if dist1 is not None and dist1 < dist2:
                    cluster = clusters.pop(i)
                    clusters[i-1].merge(cluster)
                    i -= 1
                # merge right
                elif dist2 is not None and dist2 < dist1:
                    cluster = clusters.pop(i)
                    clusters[i].merge(cluster)
                    i -= 1
    
            i += 1
    #---------------------------------------------------------------------------
    
    # return ordered list of regions
    newregions = []
    for cluster in clusters:
        cluster.xsort()
        newregions.extend(cluster.regions)

    return newregions

#-------------------------------------------------------------------------------
# Second Implementation
#-------------------------------------------------------------------------------

def rowify_regions2(regions, thresh=30):
    '''
    Divisive Clustering
    '''
    def y_distance(a, b):
        return abs(a.centery - b.centery)

    rowified = []

    workingset = regions[:]
    workingest.sort(region_compare_x)
    
    while len(workingset) > 0:
        min_y = workingset[0].centery
        min_index = 0
        for i in range[1:len(workingset)]:
            if workingset[i].centery < min_y:
                min_index = i
        rowified.append(workingset.pop(min_index))
            
        
#-------------------------------------------------------------------------------
# Rendering Functions
#-------------------------------------------------------------------------------

def create_outlined_image(input):
    """
    Turn an image into something somewhat resembling sillhouetted outlines 
    of people.
    
    This will also be an image.
    """
    # greyscale
    im = ImageOps.grayscale(input)

    # get the x and y derivatives of every pixel in the image
    sx = im.filter(SOBEL_X_KERNEL)
    sy = im.filter(SOBEL_Y_KERNEL)
    
    # add these two derivatives together to get the 2D gradient at each pixel
    im = ImageChops.add(sx,sy)
    
    # invert it, so it has a white background
    im = ImageOps.invert(im)
    
    # return it!
    return im

def render_numbers(img, regions, fontsize=24, x_offset=0.0, y_offset=-0.7):
    """
    Draw the numbers for each face to a temporary buffer, then draw them
    on the image with a white diffuse outer-glow (incase the background behind
    them is black.
    """
    # cache its size for later use
    width, height = img.size

    # create drawing buffer the same size as the input image
    buff = Image.new('L', (width, height), 'black')
    #buff = ImageChops.constant(img, value)

    # setup drawing context and font
    draw = ImageDraw.Draw(buff)
    font = ImageFont.truetype('ariblk.ttf', fontsize)

    # draw numbers on the outlined image
    for num, region in enumerate(regions):
        s = "%d" % (num+1)               # turn 'num+1' into a string
        text_w, text_h = font.getsize(s) # get the dimensions of the string
        region_w = region.rect[2]        # region width
        region_h = region.rect[3]        # region height
        xpos = region.centerx - text_w/2 + region_w*x_offset # centered, then
        ypos = region.centery - text_h/2 + region_h*y_offset #   offset coords

        draw.text((xpos, ypos), s, font=font, fill='white')  # draw it!

    # make the glow which goes around each number
    glow = buff.filter(EXPAND).filter(GAUSSIAN_KERNEL)
    
    # confusing alpha masking math. "it just works!"
    composed = Image.composite(img, ImageChops.constant(img, 'white'), ImageChops.invert(glow))
    composed = Image.composite(composed, ImageChops.invert(buff), ImageChops.invert(buff))

    # aand, we're done!
    return composed

def render_nametable(regions, width, fontsize=16, spacing=0.2):
    """
    Draw a table of names that looks like this:
    
        1. Person               4. A surprise appearance by person
        2. Another person       6. King Person the Personth
        3. Yet another person   

    ...and return it as an image.
    """
    # setup the font
    font = ImageFont.truetype('arial.ttf', fontsize)
    fontheight = font.getsize('A')[1]

    # create the list of names
    namelist = [ 
                   "%d. %s" % (num+1, (region.name or 'Undefined!'))
                   for num, region in enumerate(regions) 
               ]

    # figure out how long each name will be when it's drawn
    namewidths = [ font.getsize(name)[0] for name in namelist ]

    # set the column width to be the length of the longest name
    colwidth = float( max(namewidths) ) + fontheight * spacing
    
    # set the rowheight (including spacing)
    rowheight = fontheight + fontheight*spacing
    
    # figure out how many rows/columns we need
    cols = int(floor(width/colwidth))
    rows = int(ceil(len(namelist)/float(cols)))
    
    # create a new image of the proper size to hold these names
    nametable = Image.new('L', (width, rows*rowheight), 'white')
    
    # get ready...
    draw = ImageDraw.Draw(nametable)
    
    # ...DRAW IT!!
    row = 0
    col = 0
    for name in namelist:

        # switch to the next column when it fills up with rows
        if row >= rows:
            row = 0
            col += 1

        # where it's gunna be drawn
        x = colwidth * col
        y = rowheight * row
        
        # draw!!!
        draw.text((x, y), name, font=font, fill='black')
        
        # next row
        row += 1            

    # ...and give it back to 'em...
    return nametable

#-------------------------------------------------------------------------------
# Render the entire legend...
#-------------------------------------------------------------------------------

def render(photoregions, fontsize=16):
    """
    Turn a photo and set of regions into a nice pretty legend. The photo
    and reigons are in the PhotoRegions class that you pass.
    """
    
    # get the regions
    regions = rowify_regions(photoregions.userregions)

    # load image
    img = Image.open(photoregions.photopath)
    
    # create outline of the photo
    outlinedimg = create_outlined_image(img)
    
    # render the numbers on the outline image
    outlinedimg = render_numbers(outlinedimg, regions)
    
    # create the table of number->name mappings
    nametable = render_nametable(regions, outlinedimg.size[0], fontsize=fontsize)

    # make a new image to hold the outline and the nametable
    img_width = img.size[0]
    img_height = img.size[1]
    finalimage = Image.new('L', (img_width, img_height + nametable.size[1]), 'white')
    
    # shove the numbered-outline into the final image
    finalimage.paste(outlinedimg, (0, 0, img_width, img_height))
    
    # shove the name table into the final image
    finalimage.paste(nametable, (0, img_height, img_width, finalimage.size[1]))
    
    # ...and, at long last, the piece de resistance...
    return finalimage
