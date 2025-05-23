{{ name }}
{{ full_name }}
{% if modules %}
.. toctree::
   :maxdepth: 1

   {% for item in modules %}
   {{ item }}
   {% endfor %}
{% endif %}

{% block types %}
{% if attributes %}
.. rubric:: Attributes

.. hlist::
   :columns: 1

   {% for item in attributes %}
   - :py:attr:`{{ item }}`
   {% endfor %}
{% endif %}

{% if methods %}
.. rubric:: Methods

.. hlist::
   :columns: 1

   {% for item in methods %}
   - :py:meth:`{{ item }}`
   {% endfor %}
{% endif %}
{% endblock %}