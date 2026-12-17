<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC SAMPLE: simplified InfoPath view -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:my="http://schemas.microsoft.com/office/infopath/2003/myXSD/2011-01-20T08:30:00"
    xmlns:xd="http://schemas.microsoft.com/office/infopath/2003"
    xmlns:xdXDocument="http://schemas.microsoft.com/office/infopath/2003/xslt/xDocument">
  <xsl:template match="my:myFields">
    <html><body>
      <span xd:xctname="PlainText" xd:CtrlId="CTRL1" xd:binding="my:requesterEmail"/>
      <select xd:xctname="dropdown" xd:CtrlId="CTRL2" xd:binding="my:vendor">
        <xsl:for-each select="xdXDocument:GetDOM(&quot;Vendors&quot;)/dfs:myFields/dfs:dataFields/d:Vendors">
          <option><xsl:value-of select="@VendorName"/></option>
        </xsl:for-each>
      </select>
      <span xd:xctname="PlainText" xd:CtrlId="CTRL3" xd:binding="my:total"/>
      <span xd:xctname="FileAttachment" xd:CtrlId="CTRL4" xd:binding="my:quoteFile"/>
      <div xd:xctname="Section" xd:CtrlId="CTRL5">
        <xsl:if test="my:total &lt; 10000">
          <xsl:attribute name="style">DISPLAY: none</xsl:attribute>
        </xsl:if>
        <img xd:xctname="InkPicture" xd:CtrlId="CTRL6" xd:binding="my:approverSignature"/>
        <span xd:xctname="PlainText" xd:CtrlId="CTRL7" xd:binding="my:approverComments"/>
      </div>
    </body></html>
  </xsl:template>
</xsl:stylesheet>
