This module makes the record rules (`ir.rule`) read-only in the user
interface: they can only be defined in the code of the modules.

A rule declared in XML is applied again on each upgrade of its module, even
when it is declared inside a `<data noupdate="1"/>` section.
