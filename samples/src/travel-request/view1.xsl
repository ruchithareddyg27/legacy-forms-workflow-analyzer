<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC SAMPLE: simplified InfoPath view -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:my="http://schemas.microsoft.com/office/infopath/2003/myXSD/2012-09-04T10:11:40"
    xmlns:xd="http://schemas.microsoft.com/office/infopath/2003">
  <xsl:template match="my:myFields">
    <html><body>
      <span xd:xctname="PlainText" xd:CtrlId="CTRL1" xd:binding="my:traveler"/>
      <span xd:xctname="PlainText" xd:CtrlId="CTRL2" xd:binding="my:destination"/>
      <div xd:xctname="DTPicker" xd:CtrlId="CTRL3" xd:binding="my:departDate"/>
      <div xd:xctname="DTPicker" xd:CtrlId="CTRL4" xd:binding="my:returnDate"/>
      <select xd:xctname="dropdown" xd:CtrlId="CTRL5" xd:binding="my:costCenter">
        <option value="CC100">CC100</option><option value="CC200">CC200</option>
      </select>
      <table xd:xctname="RepeatingTable" xd:CtrlId="CTRL6" xd:binding="my:expenses/my:expense">
        <xsl:for-each select="my:expenses/my:expense">
          <tr>
            <td><span xd:xctname="PlainText" xd:CtrlId="CTRL7" xd:binding="my:category"/></td>
            <td><span xd:xctname="PlainText" xd:CtrlId="CTRL8" xd:binding="my:amount"/></td>
          </tr>
        </xsl:for-each>
      </table>
      <span xd:xctname="ExpressionBox" xd:CtrlId="CTRL9" xd:binding="sum(my:expenses/my:expense/my:amount)"/>
      <input type="button" value="Get per diem" xd:xctname="Button" xd:CtrlId="LookupRates"/>
      <input type="button" value="Send to finance" xd:xctname="Button" xd:CtrlId="GoToFinance"/>
    </body></html>
  </xsl:template>
</xsl:stylesheet>
