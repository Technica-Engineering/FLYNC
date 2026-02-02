.. _security:

****************
flync_4_security
****************

.. _macsec:

MACsec Configuration
####################

.. admonition:: Expand for Schematic
   :collapsible: closed

   .. image:: ../../_static/images/schematics/macsec_schematic.png
      :width: 1700px
      :align: left

.. autoclass:: flync.model.flync_4_security.macsec.MACsecConfig()
.. autoclass:: flync.model.flync_4_security.macsec.IntegrityWithoutConfidentiality()
.. autoclass:: flync.model.flync_4_security.macsec.IntegrityWithConfidentiality()

.. _secoc:

SecOC Configuration
###################

.. autoclass:: flync.model.flync_4_security.secoc.SecOCConfiguration()

.. _firewall:

Firewall Configuration
######################

.. autoclass:: flync.model.flync_4_security.firewall.Firewall()
.. autoclass:: flync.model.flync_4_security.firewall.FirewallRule()

