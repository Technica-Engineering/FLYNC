{{ fullname | escape | underline}}

{%- block modules %}
{%- if modules %}
.. rubric:: Modules

{% for item in modules %}
..automodule:: {{ item }}
{%- endfor %}
{% endif %}
{%- endblock %}
