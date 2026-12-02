/**
 * Unit tests for bulkAutograde
 */

import { BulkAutogradeWidget } from './index';
import { JupyterFrontEnd } from '@jupyterlab/application';
import { Notification } from '@jupyterlab/apputils';

import { requestAPI } from '../handler';
jest.mock('../handler', () => ({ requestAPI: jest.fn() }));

jest.mock('@jupyterlab/apputils', () => ({
  Notification: {
    emit: jest.fn()
  }
}));

import { BaAssignmentsList, AssignmentsList } from './bulkAutograde';

/* tests still to write */
// load list returns data.success false
// load_list_success adds the blurb of text

describe('bulkAutograde instanciation', () => {
  beforeEach(() => {
    // ensure a clean DOM for each test
    document.body.innerHTML = '';
  });

  afterEach(() => {
    jest.resetAllMocks();
    jest.restoreAllMocks();
    document.body.innerHTML = '';
  });

  it('creates base HTML fragment', async () => {
    (requestAPI as jest.Mock).mockResolvedValue({ success: 'true', value: {} });

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    expect(widget.node.querySelector('#bulkautograder_h2')).not.toBeNull();
    expect(widget.node.querySelector('#assignment-table')).not.toBeNull();
    expect(
      widget.node.querySelector('#assignment_list_default')
    ).not.toBeNull();
    expect(
      widget.node.querySelector('#refresh_assignment_list')
    ).not.toBeNull();
  });

  it('creates an AssignmentsList instance', async () => {
    (requestAPI as jest.Mock).mockResolvedValue({ success: 'true', value: {} });

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);
    const assignment_list = new AssignmentsList(
      widget,
      'assignment-table',
      'assignment_list_default',
      'refresh_assignment_list',
      new BaAssignmentsList(widget, 'results-panel-group'),
      new Map()
    );

    expect(assignment_list).toBeInstanceOf(AssignmentsList);
  });
});

describe('BulkAutogradeWidget integration', () => {
  beforeEach(() => {
    // ensure a clean DOM for each test
    document.body.innerHTML = '';
  });

  afterEach(() => {
    jest.resetAllMocks();
    jest.restoreAllMocks();
    document.body.innerHTML = '';
  });

  it('handles getAssignment API failure gracefully', async () => {
    const err = new Error('Faux network failure');
    (requestAPI as jest.Mock).mockRejectedValue(err);

    const errorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    const notificationSpy = jest.spyOn(Notification, 'emit');

    const app = {} as JupyterFrontEnd;
    new BulkAutogradeWidget(app);

    // wait for the asynchronous load_list invoked by the widget
    await new Promise(resolve => setTimeout(resolve, 0));
    expect(errorSpy).toHaveBeenCalled();

    expect(notificationSpy).toHaveBeenCalledWith(
      expect.stringContaining('Error on GET /BaAssignment'),
      'error',
      { autoClose: false }
    );
    errorSpy.mockRestore();
    notificationSpy.mockRestore();
  });

  it('shows string error if getAssignment says success:false', async () => {
    const notificationSpy = jest.spyOn(Notification, 'emit');

    (requestAPI as jest.Mock).mockResolvedValue({
      success: 'false',
      value: 'no assignments'
    });

    const app = {} as JupyterFrontEnd;
    new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    expect(notificationSpy).toHaveBeenCalledWith(
      'Error fetching gradable assignments:\nno assignments',
      'error',
      { autoClose: false }
    );
    notificationSpy.mockRestore();
  });

  it('shows string error if getAssignment says success:true', async () => {
    const notificationSpy = jest.spyOn(Notification, 'emit');

    (requestAPI as jest.Mock).mockResolvedValue({
      success: 'true',
      value: 'no assignments'
    });

    const app = {} as JupyterFrontEnd;
    new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    expect(notificationSpy).toHaveBeenCalledWith(
      'Error fetching gradable assignments:\nno assignments',
      'error',
      { autoClose: false }
    );
    notificationSpy.mockRestore();
  });

  it('builds table on success and buttons show as expected', async () => {
    (requestAPI as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === 'getAssignment') {
        return Promise.resolve({
          success: 'true',
          value: {
            assign1: { exchange: 1, locally: 0 },
            assign2: { exchange: 1, locally: 1 }
          }
        });
      }
      if ((endpoint as string).startsWith('baCollect?')) {
        return Promise.resolve({ value: '<div>collected</div>' });
      }
      return Promise.resolve({});
    });

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    const msgEl = widget.node.querySelector(
      '#assignment_list_default'
    ) as HTMLElement;
    expect(msgEl.innerHTML).toContain(
      '<p>Querying to get assignment details</p>'
    );
    const table = widget.node.querySelector(
      '#assignment-table'
    ) as HTMLTableElement;
    expect(table.querySelector('thead th')!.textContent).toContain(
      'Assignment Name'
    );

    // Check assign1 row: both buttons enabled
    let assignRow = table.querySelector(
      'tr[aria-label="assign1"]'
    ) as HTMLTableRowElement;
    expect(assignRow).not.toBeNull();

    let collectBtn = table.querySelector(
      'button[aria-label="Collect for Assignment assign1"]'
    ) as HTMLButtonElement;
    const autogradeBtn = widget.node.querySelector(
      'button[aria-label="Bulk Autograde for Assignment assign1"]'
    ) as HTMLButtonElement;

    expect(collectBtn).not.toBeNull();
    expect(collectBtn.disabled).toBe(false);
    expect(autogradeBtn).not.toBeNull();

    // Check assign2 row: collect button disabled
    assignRow = table.querySelector(
      'tr[aria-label="assign2"]'
    ) as HTMLTableRowElement;
    expect(assignRow).not.toBeNull();
    collectBtn = table.querySelector(
      'button[aria-label="Collect for Assignment assign2"]'
    ) as HTMLButtonElement;

    expect(collectBtn).not.toBeNull();
    expect(collectBtn.disabled).toBe(true);
  });
});

describe('BulkAutogradeWidget collect functionality', () => {
  beforeEach(() => {
    // ensure a clean DOM for each test
    document.body.innerHTML = '';
  });

  afterEach(() => {
    jest.resetAllMocks();
    jest.restoreAllMocks();
    document.body.innerHTML = '';
  });

  it('The collect button works correctly', async () => {
    (requestAPI as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === 'getAssignment') {
        return Promise.resolve({
          success: 'true',
          value: {
            assign1: { exchange: 1, locally: 0 },
            assign2: { exchange: 1, locally: 1 }
          }
        });
      }
      if ((endpoint as string).startsWith('baCollect?')) {
        return Promise.resolve({
          success: true,
          value: '<div>collected</div>'
        });
      }
      return Promise.resolve({});
    });

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    const notificationSpy = jest.spyOn(Notification, 'emit');
    const collectBtn = widget.node.querySelector(
      'button[aria-label="Collect for Assignment assign1"]'
    ) as HTMLButtonElement;

    // click collect
    collectBtn.click();
    await new Promise(resolve => setTimeout(resolve, 0));

    expect(notificationSpy).toHaveBeenCalled();
    expect(notificationSpy.mock.calls[0][0]).toContain('collected');
    expect(notificationSpy.mock.calls[0][1]).toBe('info');
    notificationSpy.mockRestore();
  });

  // row2 rather than row1 since row2 collect button is disabled
  it('The disabled collect button does not work function', async () => {
    const notificationSpy = jest.spyOn(Notification, 'emit');
    (requestAPI as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === 'getAssignment') {
        return Promise.resolve({
          success: 'true',
          value: {
            assign1: { exchange: 1, locally: 0 },
            assign2: { exchange: 1, locally: 1 }
          }
        });
      }
      if ((endpoint as string).startsWith('baCollect?')) {
        return Promise.resolve({
          success: true,
          value: '<div>collected</div>'
        });
      }

      return Promise.resolve({});
    });

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    const collectBtn = widget.node.querySelector(
      'button[aria-label="Collect for Assignment assign2"]'
    ) as HTMLButtonElement;

    // click collect (button is disabled, should not trigger API call)
    collectBtn.click();
    await new Promise(resolve => setTimeout(resolve, 0));

    // Should not have called notification since button was disabled
    expect(notificationSpy).not.toHaveBeenCalled();
    notificationSpy.mockRestore();
  });

  it('handles collect api failure gracefully', async () => {
    const notificationSpy = jest.spyOn(Notification, 'emit');

    (requestAPI as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === 'getAssignment') {
        return Promise.resolve({
          success: 'true',
          value: {
            assign1: { exchange: 1, locally: 0 }
          }
        });
      }
      return Promise.reject('bad');
    });

    const errorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    const collectBtn = widget.node.querySelector(
      'button[aria-label="Collect for Assignment assign1"]'
    ) as HTMLButtonElement;
    collectBtn.click();
    await new Promise(resolve => setTimeout(resolve, 0));

    expect(errorSpy).toHaveBeenCalled();
    expect(notificationSpy).toHaveBeenCalledWith(
      'Error on GET baCollect.\nbad',
      'error',
      { autoClose: false }
    );

    errorSpy.mockRestore();
    notificationSpy.mockRestore();
  });
});

describe('BulkAutogradeWidget autograde functionality', () => {
  beforeEach(() => {
    // ensure a clean DOM for each test
    document.body.innerHTML = '';
  });

  afterEach(() => {
    jest.resetAllMocks();
    jest.restoreAllMocks();
    document.body.innerHTML = '';
  });

  it('The autograde button works correctly', async () => {
    const notificationSpy = jest.spyOn(Notification, 'emit');
    (requestAPI as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === 'getAssignment') {
        return Promise.resolve({
          success: 'true',
          value: {
            assign1: { exchange: 1, locally: 0 },
            assign2: { exchange: 1, locally: 1 }
          }
        });
      }

      if ((endpoint as string).startsWith('baAutograde?')) {
        return Promise.resolve({
          success: true,
          value: '<div>autograded</div>'
        });
      }
      return Promise.resolve({});
    });

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    const table = widget.node.querySelector(
      '#assignment-table'
    ) as HTMLTableElement;
    expect(table.querySelector('thead th')!.textContent).toContain(
      'Assignment Name'
    );

    const autogradeBtn = widget.node.querySelector(
      'button[aria-label="Bulk Autograde for Assignment assign1"]'
    ) as HTMLButtonElement;

    await new Promise(resolve => setTimeout(resolve, 0));

    // click autograde
    autogradeBtn.click();
    await new Promise(resolve => setTimeout(resolve, 0));
    expect(notificationSpy).toHaveBeenCalled();
    expect(notificationSpy.mock.calls[0][0]).toContain('autograded');
    expect(notificationSpy.mock.calls[0][1]).toBe('info');
    notificationSpy.mockRestore();
  });

  it('handles autograde api failure gracefully', async () => {
    const notificationSpy = jest.spyOn(Notification, 'emit');

    (requestAPI as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === 'getAssignment') {
        return Promise.resolve({
          success: 'true',
          value: {
            assign1: { exchange: 1, locally: 0 }
          }
        });
      }
      return Promise.reject('bad');
    });

    const errorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});

    const app = {} as JupyterFrontEnd;
    const widget = new BulkAutogradeWidget(app);

    await new Promise(resolve => setTimeout(resolve, 0));

    const autogradeBtn = widget.node.querySelector(
      'button[aria-label="Bulk Autograde for Assignment assign1"]'
    ) as HTMLButtonElement;
    autogradeBtn.click();
    await new Promise(resolve => setTimeout(resolve, 0));

    expect(errorSpy).toHaveBeenCalled();
    expect(notificationSpy).toHaveBeenCalledWith(
      'Error on GET baAutograde.\nbad',
      'error',
      { autoClose: false }
    );

    errorSpy.mockRestore();
    notificationSpy.mockRestore();
  });
});
