from odoo import models, fields, api


class ImportRequirementWizard(models.TransientModel):
    _name = 'import.requirement.wizard'
    _description = 'Import Customer Requirements'

    import_file = fields.Binary(string='Upload File')
    filename = fields.Char(string='Filename')
    paste_data = fields.Text(string='Paste Data')

    def action_import(self):
        # Implementation placeholder
        return {'type': 'ir.actions.act_window_close'}
