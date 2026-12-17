<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC SAMPLE: simplified InfoPath view -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:my="http://schemas.microsoft.com/office/infopath/2003/myXSD/2012-09-04T10:11:40"
    xmlns:xd="http://schemas.microsoft.com/office/infopath/2003">
  <xsl:template match="my:myFields">
    <html><body>
      <div xd:xctname="Section" xd:CtrlId="CTRL20" xd:binding="my:financeNotes">
        <xsl:if test="my:needsVpApproval = 'true' and my:costCenter = 'CC100'">
          <xsl:attribute name="xd:disableEditing">yes</xsl:attribute>
        </xsl:if>
        <span xd:xctname="RichText" xd:CtrlId="CTRL21" xd:binding="my:financeNotes"/>
      </div>
    </body></html>
  </xsl:template>
</xsl:stylesheet>
