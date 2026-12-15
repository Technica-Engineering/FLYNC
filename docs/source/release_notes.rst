:orphan:

.. _release_notes:

Release Notes
=============

.. seealso::

   For a step-by-step description of how the FLYNC configuration model and public API changed between
   releases (and what you must update to migrate a project), see the :doc:`model_change_history`.

Release 0.16
------------

Saving preserves dots in document names
'''''''''''''''''''''''''''''''''''''''

Workspace saving now appends the configured file extension without removing dotted parts of a document name.
DBC conversion therefore keeps distinct PDU files when the input filename contains dots, instead of overwriting them.
Workspace loading recognizes the configured extensions even when document names contain additional dots.

Apps are no longer experimental
'''''''''''''''''''''''''''''''

The ``apps`` layer, ``app_bindings`` and ECU ``ipc_channels`` are now regular features. A workspace with an ``apps``
folder no longer produces the "Apps are currently experimental" warning (``FLYNC-GEN-WARN-LIFE-188``, now retired). The
standard ``flync_example`` includes an application, an app binding and an IPC channel file.

Power planes and ECU power
''''''''''''''''''''''''''

The new optional package ``flync_4_power`` models the electrical side of a system: the supply planes
(``topology/power_planes.flync.yaml``) and, per ECU, the power inputs and outputs and the wake inputs and outputs
(``power.flync.yaml``). An ECU power output names the switched plane it supplies, and the plane's feeder is derived on
load. Ethernet, CAN and LIN wake-ups name a port of the ECU. CAN partial networking uses ISO 11898-2 wake filters (ID,
ID mask, and data mask) and frame references, both checked against the frames of the port's bus. Existing workspaces
load unchanged. See :ref:`flync_4_power`.

Incremental reloads rebuild the model's wiring
''''''''''''''''''''''''''''''''''''''''''''''

``FLYNCWorkspace.update_document`` now leaves a model wired exactly as a full load wires it, however often a document is
reloaded. The links between ports, switch ports and interfaces, the sockets bound to each IP address, the derived
IPv6 solicited-node multicast memberships and the multicast groups provisioned on switch VLANs are rebuilt on each
revalidation instead of being added again to the components the reload reuses. A link removed from a topology file is
gone after the reload, a socket moved to another address leaves the old one, a switch stops carrying a group whose last
sender is removed, and the time a reload takes no longer grows with each save. Multicast groups written in a switch file
are kept.


Generating a node keeps a version override
''''''''''''''''''''''''''''''''''''''''''

``generate_node`` no longer fails with ``Input should be a valid string`` when it overrides a version field, such as the
``release`` of the system metadata, with a valid version. ``BaseVersion`` keeps the parsed version object, and validating
the model's own values again now accepts it. The workspace format does not change: the version is still written as text.


Saved switch files keep only the authored multicast groups
''''''''''''''''''''''''''''''''''''''''''''''''''''''''''

Saving a model writes the ``multicast`` groups of a switch VLAN as they were authored. The groups and ports the model
provisions from the multicast paths are rebuilt on each load and are no longer written next to the authored ones. A
switch file saved by an earlier release may already hold such groups; they load as authored, so remove them by hand
where the multicast paths provide them.


FlexRay
'''''''

FLYNC now models FlexRay clusters: the cluster timing and segments, the frames with their slot and cycle schedule, and the nodes with
their key slots. A node attaches like a CAN or LIN node, through one FlexRay port per channel and ``topology/flexray_topology.flync.yaml``.
The checks follow the FlexRay configuration constraints: slot collisions, segment sizes against the cycle, sync frames in the key
slots, and at least two coldstart nodes per channel. The CLI diagrams and converters do not cover FlexRay yet.


CAN and LIN ports
'''''''''''''''''

ECUs now describe the hardware under their CAN and LIN interfaces: ``ports/can_ports.flync.yaml`` and ``ports/lin_ports.flync.yaml``
list ports with their transceivers, and each interface is connected to its port in the ECU's ``topology.flync.yaml``.
``topology/can_topology.flync.yaml`` and ``topology/lin_topology.flync.yaml`` put the ports on their buses; an interface is on the bus its
port is wired to.

This is breaking. ``flync migrate`` and the DBC converter add a port per interface and write the bus wiring; added ports are logged for
review.

Ethernet ports in the ``ports/`` folder
'''''''''''''''''''''''''''''''''''''''

The Ethernet ports of an ECU are now called ``ethernet_ports`` (``ports/ethernet_ports.flync.yaml``, class ``EthernetPort``) and sit in
the ECU's ``ports/`` folder. ``ECUPort`` is now the base class of the port kinds.

This is breaking: a 0.15 workspace has a ``ports.flync.yaml`` in each ECU with Ethernet ports. ``flync migrate`` moves it and renames its
root key.

Multi-gigabit BASE-T and BASE-T1 speeds
'''''''''''''''''''''''''''''''''''''''

``BASET`` and ``BASET1`` MDI configs now also accept 2500, 5000, and 10000 Mbit/s, and ``BASET`` also accepts 10 Mbit/s (10BASE-T).


Compute nodes can carry metadata
''''''''''''''''''''''''''''''''

A compute node may describe itself in an optional ``compute_node_metadata.flync.yaml``, with the same fields as a
controller's ``controller_metadata``. This works at any nesting depth. Compute nodes without the file load unchanged.


LIN frames can be published by slaves and received by the master
''''''''''''''''''''''''''''''''''''''''''''''''''''''''''''''''

``LINSlaveInterface`` gained ``sender_frames`` and ``LINMasterInterface`` gained ``receiver_frames``, so both roles
read like a CAN interface: ``sender_frames`` is what the node transmits, ``receiver_frames`` what it receives. A
frame published by a slave is listed in that slave's ``sender_frames`` and in the master's (and/or another slave's)
``receiver_frames``. A frame still has exactly one publisher (``FLYNC-CMN-MAJ-UNIQ-489``). A frame that a node sends
or receives must now also appear in one of the bus's ``schedule_tables`` (``FLYNC-TOP-MAJ-CONS-490``): the master
issues a header only for frames it schedules, so an unscheduled frame would never be transmitted. Workspaces that
already scheduled every frame they referenced load unchanged.


Namespaces for SOME/IP services and PDUs
''''''''''''''''''''''''''''''''''''''''

Services under ``communication/someip/services`` and PDUs under ``communication/channels/pdus`` may now be stored
in sub-folders, so two people can define an object with the same name in parallel. Every sub-folder is a
namespace segment: ``abc/def/CameraService.flync.yaml`` holding ``name: CameraService`` is loaded as
``abc::def::CameraService``. Objects outside any sub-folder keep their plain name, so existing workspaces load
unchanged.

The qualified name is the name everywhere after loading, so a ``pdu_ref`` to a PDU in a sub-folder must be written
``abc::PDU_Name``; the plain name only resolves a PDU stored directly in ``pdus``. Saving a workspace writes the
objects back into the same sub-folders. The behavior is declared per field with the new ``Namespaced`` annotation
(``flync.core.annotations``), next to ``External``; see :ref:`field_annotations`.


Internal model parts moved; some error ids changed module code
''''''''''''''''''''''''''''''''''''''''''''''''''''''''''''''

The private ``flync.model._model_parts`` package is gone. The ``FLYNCModel`` mixins now live in
``flync.core.utils.model_mixins``, the application-reference checks in ``flync.core.validators.app_references``,
and the check that a CAN (non-J1939) frame must not pack a PDU carrying an SPN is a validator of
:class:`~flync.model.flync_4_communication.FLYNCChannelConfig`. The public ``FLYNCModel`` API is unchanged.

Because the module segment of an error id follows the package the code lives in, these ids changed from
``FLYNC-GEN-...`` to ``FLYNC-CMN-...``: 169, 173, 174 (multicast), 367 (SPN on a CAN PDU), 409, 410, 411, 413,
414, 416 and 417 (application references). Update any suppression or assertion that matches them by full id.


Conditional ECU ports and topology
''''''''''''''''''''''''''''''''''

The reference documentation now states that only ``ecu_metadata.flync.yaml`` and ``controllers/`` are
required for every ECU. ``ports.flync.yaml`` is required only when the ECU has Ethernet ports or a switch,
and ``topology.flync.yaml`` only when it has internal connections. This matches the model defaults and
``examples/flync_example``, where CAN/LIN/J1939-only ECUs have neither file.

Conditional ECU ports and topology
''''''''''''''''''''''''''''''''''

The reference documentation now states that only ``ecu_metadata.flync.yaml`` and ``controllers/`` are
required for every ECU. ``ports.flync.yaml`` is required only when the ECU has Ethernet ports or a switch,
and ``topology.flync.yaml`` only when it has internal connections. This matches the model defaults and
``examples/flync_example``, where CAN/LIN/J1939-only ECUs have neither file.

CLI Improvements
'''''''''''''''''

* ``flync validate --verbose`` accepts ``--node`` and runs the same five layers (folder structure, YAML syntax,
  schema, field values, system-wide) against that node type as the root model, so a single ECU, switch or
  SOME/IP directory can be debugged layer by layer. Previously ``--verbose`` was silently ignored together with
  ``--node`` and only the summary tables were printed. ``run_debug`` takes the node as its second argument.

* The example-validation gate (``scripts/ci/validate_examples.py``) runs ``--verbose``, so a failing example names the layer its problem came from.

* ``generate-system-uml`` ends each diagram with a *Generation Info* box (``--no-generation-info`` omits it).

* ``generate-system-uml --help`` groups the options into Output, Scope and Annotations for easier usage.

* ``generate-system-uml`` draws each ECU port's PHY between the port and its MAC: ``PHY`` for an external chip, ``IntPHY`` for one
  integrated in the controller, labelled with the xMII type, speed and role.

* ``generate-system-uml --view`` adds ``gptp``, ``macsec``, ``can`` and ``lin`` next to the default ``ethernet`` view.
  CAN/LIN-only workspaces can now be drawn.

* ``generate-system-uml`` adds ``--host-controllers`` (switch host controllers), ``--compute-nodes`` (compute nodes and
  virtual switches inside controllers) and ``--node ECU`` (draw one ECU folder, validated on its own).

* ``generate-system-uml --qos-info`` no longer fails with ``AttributeError`` on real workspaces.

* ``generate-system-uml`` drops ``--ptp-info`` and ``--macsec-info``; ``--view gptp`` and ``--view macsec`` show the same
  configuration on the whole diagram.

J1939 frames addressed by name or CAN id
''''''''''''''''''''''''''''''''''''''''

* J1939 frames are declared on a :class:`~flync.model.flync_4_bus.can_bus.CANBus` as
  :class:`~flync.model.flync_4_signal.frame.J1939Frame` (``type: j1939``). A J1939 frame carries a single
  Parameter Group, identified by its PGN (priority, PDU format, PDU specific, data and extended data pages),
  and always has an 8-byte data field.
* A node lists the J1939 frames it sends / receives via ``j1939_sender_frames`` and
  ``j1939_receiver_frames``. A
  :class:`~flync.model.flync_4_signal.j1939_frame_ref.J1939FrameRef` addresses its frame by ``frame_ref``
  (the frame name) and/or by ``can_id`` (the full on-bus CAN identifier, Source Address in its low byte);
  the bus is that of the owning :class:`~flync.model.flync_4_ecu.can_interface.CANInterface`.
* ``j1939_name`` is the mandatory identity of a J1939 node; ``source_address`` is optional and claimed
  at runtime. Declaring an SA without a NAME (or frame references without a NAME) is rejected.
* Several J1939 frames on a bus may share a PGN, and a bus reached by a J1939 node may also carry classical
  CAN frames. J1939 frame names are unique per bus, and every referenced frame (by name or CAN id) must
  resolve to a J1939 frame declared on the interface's bus.
* ``J1939Frame`` names must be unique on a CAN bus: a node addresses a J1939 frame by name, so a duplicate
  is rejected (``FLYNC-BUS-MAJ-UNIQ-426``) instead of silently shadowing the frame declared earlier.

LIN frame references drop ``bus_ref``
'''''''''''''''''''''''''''''''''''''

A :class:`~flync.model.flync_4_ecu.lin_interface.LINFrameRef` in the ``sender_frames`` / ``receiver_frames`` of a
LIN interface now holds only ``frame_ref``. The bus is that of the owning interface; the reference's own
``bus_ref`` was never used. ``flync migrate`` (``v0_15_to_0_16``) removes it from existing workspaces.

Variant Management
'''''''''''''''''''

A new optional model domain, :ref:`flync_4_variability <variability>`, lets one workspace hold every product
variant of a system, covering optional ECUs and architecture alternatives. A ``variability/`` folder declares
the feature model and the variants, and a ``variant_condition`` on an ECU's ``ecu_metadata`` or on a system
topology entry marks what varies. The loader resolves one variant before validation, so existing models and
validators are unchanged and workspaces without ``variability/`` load as before. ``flync validate`` checks
every variant, the new ``flync variants`` commands list, trace, and diff them, and the SDK can select,
validate and export variants. See :ref:`variability` and the examples in :ref:`variability_examples`.


Schema errors in optional documents are reported
''''''''''''''''''''''''''''''''''''''''''''''''

A schema error inside an existing document of an optional field - for example an out-of-range ``node_id`` in
``topology/ethernet_topology.flync.yaml``, or an unknown key in an ECU's ``topology.flync.yaml`` - was discarded
together with the document: the field was left out without a word, and only its consequences were reported, such
as unconnected ports or a topology "missing". The error is now reported in the document, at its line, and the
validation fails. A workspace that passed before because such a document was silently dropped now reports it.


Validation uses the workspace's configuration
''''''''''''''''''''''''''''''''''''''''''''''

``validate_workspace`` and ``flync validate`` read the ``.flync/config.yaml`` of a workspace folder when no
configuration is passed, as loading the workspace does. A workspace whose configuration changes how it is read,
such as its file extensions, was reported ``EMPTY`` or broken before.


MII-Lite
''''''''

:class:`~flync.model.flync_4_ecu.mii.MII` has a new ``lite`` flag (default ``false``) for MII without the TX_ER, RX_ER, CRS and COL
signals. It carries full duplex only.

New xMII type: QSGMII
'''''''''''''''''''''

:class:`~flync.model.flync_4_ecu.mii.QSGMII` is a new ``mii_config`` type: four 10/100/1000 Mbps channels over one serial link.

Structured converter options as JSON
''''''''''''''''''''''''''''''''''''

Converter configuration fields that are mappings or lists — for example ``package_paths`` and ``sender_ecus``
of the ARXML converter — are prompted, previewed and passed as JSON text in the CLI, the interactive prompt,
the TUI and the GUI. An empty value leaves the field unset so its default applies, and invalid JSON is reported
against the offending field. Nested model fields are shown in the preview but are not offered as command-line
options.

Deprecated CLI commands are removed
'''''''''''''''''''''''''''''''''''

The hidden, deprecated ``flync info list-*`` commands and the ``display-vlan-info``, ``display-service-info``,
``display-repo-structure`` and ``debug`` commands are removed; see the replacements in the
:doc:`model_change_history`.

CAN FD data-phase rates
'''''''''''''''''''''''

``CANBus.fd_baud_rate`` now also accepts 500 000 and 1 000 000 bit/s. Real systems pair a 250 kbit/s nominal
bus with a 500 kbit/s data phase, or a 500 kbit/s nominal bus with 1 Mbit/s. Those values were previously
rejected, so a converter had to fall back to classical CAN (dropping every 64-byte frame) or to its default
data phase; the DBC loader silently used 2 Mbit/s for a ``BaudrateCANFD`` of 500 kbit/s or 1 Mbit/s. Nominal
bit rates of 250 kbit/s, 500 kbit/s and 1 Mbit/s were and remain supported.

Unrepresentable bit rates are reported as unsupported
'''''''''''''''''''''''''''''''''''''''''''''''''''''

A ``Baudrate`` / ``BaudrateCANFD`` value the FLYNC model cannot hold is content the DBC target format cannot
express, so the DBC loader now records it in the conversion report's ``unsupported`` group instead of
``skipped``. The bus still uses the configured fallback rate.

Deprecated ``system_topology`` key is removed
'''''''''''''''''''''''''''''''''''''''''''''

``FLYNCTopology`` no longer accepts the ``system_topology`` alias, which was deprecated in release 0.14 in favor of
``ethernet_topology``. The system Ethernet topology must be stored in ``topology/ethernet_topology.flync.yaml``; a
workspace that still uses ``topology/system_topology.flync.yaml`` must rename the file. The deprecation warning
``FLYNC-TOP-WARN-LIFE-229`` is no longer raised. See the :doc:`model_change_history`.


Converter front ends keep flag defaults and combinations
''''''''''''''''''''''''''''''''''''''''''''''''''''''''

The desktop converter GUI and the TUI show an ``enum.Flag`` option as one checkbox per atomic member, initialised from
the field's default. An untouched option is left out of the configuration, so the converter applies its own
default: a default selecting every member checks every box, one selecting no member checks none, and a
combined default checks its members. Any combination of members can be selected, including an empty selection
where the converter configuration permits ``NONE``; a field that rejects an empty selection reports the model
error. Checking a subset, such as ``SYSTEM`` and ``ECU`` of ``extracts``, reaches the converter as that
combination instead of the first member. Plain enums keep their dropdown.

On the command line a flag option takes member names joined with ``|`` or ``,``, such as
``--dst-extracts "SYSTEM|ECU"``, an alias such as ``ALL``, or ``""`` for none; before, only a single member name
was accepted. The conversion preview writes a combination the same way, so a previewed command runs as shown,
and quotes it for ``cmd`` on Windows. The interactive prompt reads the same format.
