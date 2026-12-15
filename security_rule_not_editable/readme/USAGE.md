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
adjusts an existing rule. The XML loader and the installation and
uninstallation hooks are allowed as well.

A few native features switch a rule on and off at runtime, outside of any
module loading: project sharing activates
`project.project_task_rule_portal_project_sharing` and
`hr_timesheet.timesheet_line_rule_portal_user` when a project gets its first
collaborator. Those rules are listed in `DATA_DRIVEN_RULES` in
`models/ir_rule.py`, together with the only field the feature is allowed to
write (`active`).
