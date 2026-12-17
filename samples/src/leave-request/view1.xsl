<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC SAMPLE: simplified InfoPath view -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:my="http://schemas.microsoft.com/office/infopath/2003/myXSD/2014-03-11T14:05:22"
    xmlns:xd="http://schemas.microsoft.com/office/infopath/2003"
    xmlns:xdXDocument="http://schemas.microsoft.com/office/infopath/2003/xslt/xDocument"
    xmlns:dfs="http://schemas.microsoft.com/office/infopath/2003/dataFormSolution">
  <xsl:template match="my:myFields">
    <html><body>
      <table>
        <tr><td>Employee</td><td>
          <span class="xdTextBox" xd:xctname="PlainText" xd:CtrlId="CTRL1" xd:binding="my:employeeName"><xsl:value-of select="my:employeeName"/></span>
        </td></tr>
        <tr><td>Manager</td><td>
          <object xd:xctname="{61E40D31-993D-4777-8FA0-19CA59B6D0BB}" xd:CtrlId="CTRL2" xd:binding="my:manager"/>
        </td></tr>
        <tr><td>Leave type</td><td>
          <select class="xdComboBox" xd:xctname="dropdown" xd:CtrlId="CTRL3" xd:binding="my:leaveType">
            <xsl:for-each select="xdXDocument:GetDOM(&quot;LeaveTypes&quot;)/dfs:myFields/dfs:dataFields/d:SharePointListItem_RW">
              <option><xsl:value-of select="d:Title"/></option>
            </xsl:for-each>
          </select>
        </td></tr>
        <tr><td>Start</td><td>
          <div class="xdDTPicker" xd:xctname="DTPicker" xd:CtrlId="CTRL4" xd:binding="my:startDate"/>
        </td></tr>
        <tr><td>End</td><td>
          <div class="xdDTPicker" xd:xctname="DTPicker" xd:CtrlId="CTRL5" xd:binding="my:endDate"/>
        </td></tr>
        <tr><td>Half day</td><td>
          <input type="checkbox" xd:xctname="CheckBox" xd:CtrlId="CTRL6" xd:binding="my:halfDay"/>
        </td></tr>
        <tr><td>Justification</td><td>
          <span class="xdTextBox" xd:xctname="PlainText" xd:CtrlId="CTRL7" xd:binding="my:justification">
            <xsl:if test="my:leaveType != &quot;Unpaid&quot;">
              <xsl:attribute name="style">DISPLAY: none</xsl:attribute>
            </xsl:if>
            <xsl:value-of select="my:justification"/>
          </span>
        </td></tr>
      </table>
      <input type="button" class="langFont" value="Submit" xd:xctname="Button" xd:CtrlId="SubmitButton"/>
    </body></html>
  </xsl:template>
</xsl:stylesheet>
