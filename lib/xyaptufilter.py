"""
Copyright (c) 2004, CherryPy Team (team@cherrypy.org)
All rights reserved.

Redistribution and use in source and binary forms, with or without modification, 
are permitted provided that the following conditions are met:

    * Redistributions of source code must retain the above copyright notice, 
      this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above copyright notice, 
      this list of conditions and the following disclaimer in the documentation 
      and/or other materials provided with the distribution.
    * Neither the name of the CherryPy Team nor the names of its contributors 
      may be used to endorse or promote products derived from this software 
      without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND 
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED 
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE 
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE 
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL 
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR 
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER 
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, 
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE 
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""
######################################################################
## History:
##
## 0.1.8   : 2005-03-03 Bugfixed the footer having an invalid DNS. (remco)
## 0.1.7   : 2005-02-03 added cpg.response.xyaptuTemplate.noHeader and
##           .noFooter boolean checking support. If set to true, the
##           header/footer will not be added to the output. (remco)
## 0.1.6   : 2005-02-03 added a dnsCallback to the root filter constructor.
##           renamed the template parameters to resemble callbacks, instead
##           of templates. (remco)
## 0.1.5   : 2005-02-03 added handling for a parameterlist, from the __init__
##           of XyaptuTemplating. (remco)
## 0.1.4   : 2005-02-02 the headercallback is now called _after_ the request
##           object has been executed, but _before_ any of the results are
##           parsed. This way it's possible to handle sessions for the header
##           callback. (which was my initial intent) (remco)
##           cpg.response.xyaptuTemplate is provided before the mapped object
##           is called though. The header will use this DNS as well. This should
##           still provide support for a start DNS, set in the headercallback.
## 0.1.3   : 2005-02-01 Changed callbacks and registration: tuple should now
##           be returned by the callback, instead of in the registration.(remco)
## 0.1.2   : 2004-12-08 Allow for header and footer with callbacks (remco)
## 0.1.1   : 2004-12-07 now allows sub templates wich don't interfere
##           with other templates returned in the same 'stream' (remco)
## 0.1.0   : 2004-12-07 it works! (remco boerma)
## 0.0.0   : 2004-12-07 initial alpha (remco boerma)
######################################################################

from cherrypy.lib.filter.basefilter import BaseInputFilter, BaseOutputFilter
from cherrypy import cpg
import xyaptu, types
from cStringIO import StringIO
from os.path import exists as validFileName

class XyaptuTemplating:
    def __init__(self,*handleThese):
        """ Create a new container for xyaptu templating, per response.
        pass parameters that will be 'self.handle(paramd)'d one at a time.
        Members: 
            dict dns : Dynamic Name Space , the dictionary with all the values to be 
                       be used for the templating. 
            list templateTexts: The list where all the template texts are kept.
        
        """
        self.setup(*handleThese)

    def setup(self,*parameters):
        """ Setup member variables, or clear them. """
        self.dns = {} 
        self.templateTexts = []
        for param in parameters:
            self.handle(param)
        
    def handle(self,response):
        """ Handle a response, no enumerable types are supported here!
        (only strings that is)"""
        if hasattr(response,'keys'):
            ## dictionary like objects
            self.dns.update(response)
        elif hasattr(response,'read'):
            ## file handle objects
            self.templateTexts.append(response.read())
        else:
            ## suppose string
            if validFileName(response):
                ## it's a valid filename: read the file
                f= file(response,'r')
                self.templateTexts.append(f.read())
                f.close()
            else:
                ## it's not a valid filename: let's use the string itself
                self.templateTexts.append(response)
            
    def expandedTemplate(self):
        """ Expand the template gathered using handle with self.dns."""
        templateFile = StringIO("".join(self.templateTexts))
        result = StringIO()
        xcp = xyaptu.xcopier(self.dns,ouf=result)
        xcp.xcopy(templateFile)
        self.setup() # clear old data!!
        # this was the pain in the @ss for using the footer code
        # with keeping the dns intact.
        result.reset()
        return result.read()

class XyaptuFilter(BaseOutputFilter,BaseInputFilter):
    def __init__(self,
                 headerCallback=None,
                 footerCallback=None,
                 dnsCallback = None):
        """headerTemplate and footerTemplate are functions
        returning a tuples of (template,DocumentNameSpace).
        @param headerTemplate: function returning (template,DNS)
        @type headerTempalte: function called every request
        @param footerTemplate: function returning (template,DNS)
        @type footerTemplate: function called every request
        @returns: nothing
        """
        self.headerTemplate = headerCallback
        self.footerTemplate = footerCallback
        self.dnsTemplate = dnsCallback 

    def setHeader(self):
        if not self.headerTemplate:
            return
        if getattr(cpg.response.xyaptuTemplate,'noHeader',False):
            cpg.response.xyaptuTemplate.noHeader = False
            return 
        # setup a templating environment
        template = XyaptuTemplating(cpg.response.xyaptuTemplate.dns)
        # get the (template,DNS) result fom the template
        # callback
        t = self.headerTemplate()
        # handle them seperately
        template.handle(t[1])
        template.handle(t[0])
        # store the result in cpg.resonse.beforeBody
        cpg.response.body = template.expandedTemplate()

    def getFooter(self):
        if not self.footerTemplate:
            return 
        if getattr(cpg.response.xyaptuTemplate,'noFooter',False):
            cpg.response.xyaptuTemplate.noFooter = False
            return 
        template = XyaptuTemplating(cpg.response.xyaptuTemplate.dns)
        # get result from callback
        t = self.footerTemplate()
        template.handle(t[1])
        template.handle(t[0])
        return template.expandedTemplate()

    def afterRequestBody(self):
        "make sure the templating is setup, so the requested method can use it"
        cpg.response.xyaptuTemplate = XyaptuTemplating()

    def handleAResponse(self,response):
        cpg.response.xyaptuTemplate.handle(response)
        

    def beforeResponse(self,fakeResponse=None):
        """ Called before starting to write response.
        The object has already been called. 
        Handle all the results possible:
        - dict
        - string
        - generator
        - tuples
        - lists
        - opened files
        """
        # moved till 'after' the call
        # self.setHeader()
        if cpg.response.headerMap.get('Content-Type') not in ['text/html']:
            return
        if fakeResponse!= None:
            response = fakeResponse
        else:
            response = cpg.response.body
            # clear the cpg.response.body, as it has to be a string for cherrypy to be able
            # to work . (@2004-12-07) because, right after the beforeReponse call CP2
            # will determine the 'response-length' . But as we're stuk here, as this function
            # might be called more then once. .
            # This might be tested more, cause it might well be 'beforeResponse' being called only once,
            # and all other calls are recursive calls.. .
##            try:
##                cpg.response.body = cpg.response.beforeBody
##            except:
##                cpg.response.body = ''
            cpg.response.body = ''
            # call the start Document Name Space callback
            # so we have something to start with 
            if self.dnsTemplate:
                self.handleAResponse(self.dnsTemplate()) 
            
        responseType = type(response)
        if responseType in [types.GeneratorType,types.ListType, types.TupleType]:
            for resp in response:
                if hasattr(resp,'__len__') and type(resp) in [types.GeneratorType,types.ListType, types.TupleType]:
                    if len(resp)==2:
                        # test for a special case:
                        # first param is a filename or templatetext
                        # and the second parameter is a dict.
                        # this is given using a yield (otherwise, their handled seperately)
                        if (type(resp[0]) in types.StringTypes) and hasattr(resp[1],'keys'):
                            tempTemplating = XyaptuTemplating()
                            try:
                                # if possible, add the dictionary already built
                                # so shared variables can be entered before the use
                                # of this script (as they're already yielded right!)
                                # but the dictionary used here _must not_ be used
                                # in the cpg.response.xyaptuTemplate.dns!!
                                # as the data in the dict in resp[1] might have data
                                # wich could overwrite 'more important' data 
                                tempTemplating.handle(cpg.response.xyaptuTemplate.dns)
                            except:
                                # if it's not here, it should not crash. . .
                                pass
                            # let it handle the template
                            tempTemplating.handle(resp[0])
                            # let it handle the dictionary
                            tempTemplating.handle(resp[1])
                            # now get the resulting template and feed it, 
                            # as if it was given this way from the yield. 
                            self.handleAResponse(tempTemplating.expandedTemplate())
                            del tempTemplating
                            continue
                # recursive effect to allow "yield (dict,string)"
                self.beforeResponse(resp) 
                    
        else:
            self.handleAResponse(response)
        # set content-length based on response-body
        # to bad this can't be done yet, as the filter is not yet ready,
        # so it should be able to do the changing.
        if fakeResponse == None:
            # so no fake!!!
            self._beforeResponseFullBody()   
  
    def _beforeResponseFullBody(self):
        """ Called before writing the full response body """
        try:
            ct = cpg.response.headerMap['Content-Type']
        except:
            ct = None
        if ct in ['text/html',None]:
            self.setHeader() # sets cpg.response.body
            footer = self.getFooter()
            if not footer:
                footer = ""
            cpg.response.body += cpg.response.xyaptuTemplate.expandedTemplate() + footer
            cpg.response.headerMap['Content-Length']=`len(cpg.response.body)`
            # allow for the new method of handling cpg.response.body
            # as if it was iterable: so create it a list of 1 item
            cpg.response.body = [cpg.response.body]
        else:
            pass 
            #print ct