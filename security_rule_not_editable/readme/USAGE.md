Install the module, then define the record rules in the XML files of your own
modules:

```xml
<odoo>
    <data noupdate="1">
        <record id="my_model_rule" model="ir.rule">
            <field name="name">My rule</field>
            <field name="model_id" ref="model_my_model"/>
            <field name="domain_force">[('user_id', '=', user.id)]</field>
        </record>
    </data>
</odoo>
```

Any attempt to create or modify a rule from the user interface raises an
error. The values defined in the code are applied when the module is
installed or upgraded.

The code is still allowed to change a rule: a `migrations/` script, which runs
while the module is upgraded, can update it, which is how a data migration
adjusts an existing rule.
