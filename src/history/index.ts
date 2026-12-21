import { JupyterFrontEnd } from '@jupyterlab/application';

import { Widget } from '@lumino/widgets';

import { HistoryList } from './history';
// import { requestAPI } from '../handler';

export class HistoryWidget extends Widget {
  app: JupyterFrontEnd;

  constructor(app: JupyterFrontEnd) {
    super();
    this.app = app;

    // In the exchange istelf, the "get submission" action checks for subscription, *and instructor role*.
    this.node.innerHTML = [
      '<div id="history_widget" class="tab-pane">',
      '  <h2 id="history_h2">NbExchange Interaction History</h2>',
      '  <div id="history-toolbar" class="row list_toolbar" >',
      '    <div class="col-sm-8 no-padding history-activity">',
      '      <p>This is a history of activity for <em>all</em> courses you have interacted with &mdash; according to the exchange service.</p>',
      '      <p>The <em>current course</em> is placed first in the list, and highlighted.</p>',
      '      <p>If you were an instructor on a course, you have some additional features for those courses:</p>',
      '      <ul>',
      '        <li>A "Download" button is provided to download a specific submission into your home directory.</li>',
      '        <li>For the <em>current course</em>, a "Collect" button will do an NbGrader <samp>Collect</samp> operation, replacing whatever is already there.</li>',
      '      </ul>',
      '    </div>',
      '    <div class="col-sm-4 no-padding tree-buttons">',
      '      <span id="history_buttons" class="pull-right toolbar_buttons">',
      '        <button id="refresh_history_list" title="Refresh history list" class="btn btn-default btn-xs"><i class="fa fa-refresh"></i></button>',
      '      </span>',
      '    </div>',
      '  </div>',
      '  <div id="history-loading" class="history-loading" role="status" aria-live="polite" hidden>',
      '    <span class="history-loading-spinner" aria-hidden="true"></span>',
      '    <span>Loading history…</span>',
      '  </div>',
      '  <div class="panel-group" id="actions-panel-group">',
      '  </div>',
      '</div>'
    ].join('\n');
    this.node.style.overflowY = 'auto';

    new HistoryList(this, 'actions-panel-group', 'refresh_history_list');
  }
}
