.. highlight:: shell

============
Installation
============


Stable release
--------------

.. warning::
    Currently no official release exists, so this installation method will be available in the future!

To install flync, run this command in your terminal:

.. code-block:: console

    $ pip --extra-index-url=https://nexus.technica-engineering.net/repository/pypi-private install flync

This is the preferred method to install flync, as it will always install the most recent stable release.

If you don't have `pip`_ installed, this `Python installation guide`_ can guide
you through the process.

.. _pip: https://pip.pypa.io
.. _Python installation guide: http://docs.python-guide.org/en/latest/starting/installation/


From sources
------------

The sources for flync can be downloaded from the `Gitlab repo`_.

Clone the public repository:

.. code-block:: console

    $ git clone https://git.technica-engineering.net/eth-protocol-and-someip-cluster/flync

Once you have a copy of the source, you can install it with:

.. code-block:: console

    $ pip install -e ./flync/ --config-settings editable_mode=compat


.. _Gitlab repo: https://git.technica-engineering.net/eth-protocol-and-someip-cluster/flync
