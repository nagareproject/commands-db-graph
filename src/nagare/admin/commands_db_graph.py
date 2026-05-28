# --
# Copyright (c) 2014-2026 Net-ng.
# All rights reserved.
#
# This software is licensed under the BSD License, as described in
# the file LICENSE.txt, which you should have received as part of
# this distribution.
# --

import re
import operator

import sqlalchemy_db_graphing as sdg

from nagare import commands
from nagare.admin import command
from nagare.services.database import Database

Database.CONFIG_SPEC['__many__']['graph'] = {
    'theme': 'string(default="blue")',
    'legend': 'boolean(default=True)',
    'style': {
        'table_style': 'string(default=None)',
        'table_name_style': 'string(default=None)',
        'header_style': 'string(default=None)',
        'schema_name_style': 'string(default=None)',
        'pk_style': 'string(default=None)',
        'fk_style': 'string(default=None)',
        'pk_fk_style': 'string(default=None)',
        'column_style': 'string(default=None)',
        'legend_style': 'string(default=None)',
    },
    '___many___': 'string(help="Graph attributes, see https://graphviz.org/docs/graph/")',
}


# Hot patch to put the primary keys on top of the generated table schema
def generate_table_html(table_dict, style_options, generate_table_html=sdg.graph.generate_table_html):
    table_dict['columns'].sort(key=operator.itemgetter('primary_key'), reverse=True)

    return generate_table_html(table_dict, style_options)


sdg.graph.generate_table_html = generate_table_html


class Graph(command.Command):
    DESC = 'generate graph of the database tables'
    WITH_STARTED_SERVICES = True

    def set_arguments(self, parser):
        parser.add_argument('output', help='`dot` to display the raw graphviz description or <filename>.[svg|png]')
        parser.add_argument('--db', help='name of the db section')

        super().set_arguments(parser)

    @staticmethod
    def extract_parameters(theme, legend, style, **graphviz_config):
        return theme, legend, style, graphviz_config

    @classmethod
    def run(cls, db, output, database_service):
        metadatas = {metadata.name: metadata for metadata in database_service.metadatas}

        if not db:
            if len(metadatas) == 1:
                db = next(iter(metadatas))
            else:
                raise commands.ArgumentError('missing --db option')

        theme, legend, style, graphviz_config = cls.extract_parameters(**database_service.plugin_config[db]['graph'])
        style = sdg.PRESETS[theme] | {k: v for k, v in style.items() if v is not None}

        graph = sdg.generate_graph_as_pydot(metadatas[db], style, display_legend=legend, **graphviz_config)

        if output == 'dot':
            print(graph)
        else:
            format = 'svg_inline' if output.endswith('.svg') else 'png'
            content = graph.create(format=format)

            if format == 'svg_inline':
                replace = f'<svg id="nagare-database-{db}" class="nagare-database"'.encode('utf-8')
                content = re.sub(rb'<svg\s+width="[^"]+"\s+height="[^"]+"', replace, content, count=1)

            with open(output, 'wb') as f:
                f.write(content)

        return 0
