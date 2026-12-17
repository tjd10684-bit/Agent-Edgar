'use strict';

const assert = require('assert');
const Module = require('module');
const path = require('path');

const database = process.argv[2];
if (!database) {
    throw new Error('Provide the path to a fictional Open ERP example database.');
}

const commands = {};
const tools = {};
let snapshotConfirmation = 'Use Snapshot';
let pairingWarning = '';
let inputValues = [];
const openedUrls = [];
const state = new Map();
const secrets = new Map();
const vscode = {
    commands: {
        registerCommand(name, implementation) {
            commands[name] = implementation;
            return { dispose() {} };
        }
    },
    window: {
        showOpenDialog: async () => [{ scheme: 'file', fsPath: database }],
        showInputBox: async () => inputValues.shift(),
        showWarningMessage: async (message) => {
            if (message.includes('Edgar will receive')) {
                pairingWarning = message;
                return 'Pair with Open ERP';
            }
            return snapshotConfirmation;
        },
        showInformationMessage() {}
    },
    workspace: {
        getConfiguration: () => ({
            get: (key) => key === 'gmailAccount'
                ? 'me@example.com'
                : { MMC: 'https://www.mcmaster.com/{part}/', Evil: 'http://example.com/{part}' }
        })
    },
    env: {
        openExternal: async (uri) => { openedUrls.push(typeof uri === 'string' ? uri : uri.value); return true; }
    },
    Uri: { parse: (value) => ({ value }) },
    lm: {
        registerTool(name, implementation) {
            tools[name] = implementation;
            return { dispose() {} };
        }
    },
    MarkdownString: class {
        constructor() { this.value = ''; }
        appendText(value) { this.value += value; }
    },
    LanguageModelTextPart: class { constructor(value) { this.value = value; } },
    LanguageModelToolResult: class { constructor(content) { this.content = content; } },
    CancellationError: class extends Error {}
};
const originalLoad = Module._load;
Module._load = function (request, ...args) {
    return request === 'vscode' ? vscode : originalLoad.call(this, request, ...args);
};
require(path.join(__dirname, '..', 'src', 'extension.js')).activate({
    extensionPath: path.join(__dirname, '..'),
    subscriptions: [],
    globalState: {
        get: (key) => state.get(key),
        update: async (key, value) => state.set(key, value)
    },
    secrets: {
        get: async (key) => secrets.get(key),
        store: async (key, value) => secrets.set(key, value),
        delete: async (key) => secrets.delete(key)
    }
});
Module._load = originalLoad;

const originalFetch = global.fetch;
let editStepBody;
let planBody;
let documentBody;
let documentListBody;
let documentOpenBody;
let moduleBody;
let recordBody;
let timestampsBody;
let jobsBody;
let blanketsBody;
let materialsBody;
let togetherBody;
let crystalBallBody;
let numbersBody;
const contactRequests = [];
const timestampRequests = [];
let contactFailure = false;
global.fetch = async (url, options) => {
    const route = new URL(url).pathname;
    if (route === '/v1/contacts/query') {
        contactRequests.push(JSON.parse(options.body));
        if (contactFailure) {
            return {
                ok: false, status: 403,
                text: async () => JSON.stringify({ error: { message: 'Contact Registry permission denied.' } })
            };
        }
    }
    if (route === '/v1/jobs/query') {
        jobsBody = JSON.parse(options.body);
    }
    if (route === '/v1/crystal-ball/parts') {
        numbersBody = JSON.parse(options.body);
    }
    if (route === '/v1/parts/ordered-together') {
        togetherBody = JSON.parse(options.body);
    }
    if (route === '/v1/crystal-ball/show-parts') {
        crystalBallBody = JSON.parse(options.body);
    }
    if (route === '/v1/modules/open') {
        moduleBody = JSON.parse(options.body);
    }
    if (route === '/v1/records/open') {
        recordBody = JSON.parse(options.body);
    }
    if (route === '/v1/records/timestamps') {
        timestampsBody = JSON.parse(options.body);
        timestampRequests.push(timestampsBody);
    }
    if (route === '/v1/blankets/query') {
        blanketsBody = JSON.parse(options.body);
    }
    if (route === '/v1/orders/materials') {
        materialsBody = JSON.parse(options.body);
        assert.strictEqual(options.headers.Authorization, 'Bearer paired-token');
    }
    if (route === '/v1/parts/edit-step') {
        editStepBody = JSON.parse(options.body);
    }
    if (route === '/v1/material-plans/add-lines') {
        planBody = JSON.parse(options.body);
    }
    if (route === '/v1/documents/show') {
        documentBody = JSON.parse(options.body);
    }
    if (route === '/v1/documents/list') {
        documentListBody = JSON.parse(options.body);
    }
    if (route === '/v1/documents/open') {
        documentOpenBody = JSON.parse(options.body);
    }
    const result = route === '/v1/pair'
        ? {
            api_version: '1',
            access_token: 'paired-token',
            database_name: 'training.sqlite3',
            capabilities: [
                'jobs.query', 'blankets.query', 'parts.operations', 'parts.open', 'parts.edit_step', 'material_plans.add_lines',
                'contacts.query', 'contacts.identities', 'documents.show', 'modules.open', 'records.open', 'records.timestamps',
                'orders.materials',
                'parts.ordered_together', 'crystal_ball.show_parts', 'crystal_ball.parts', 'documents.list', 'documents.open'
            ]
        }
        : route === '/v1/crystal-ball/parts'
            ? { year: 2026, parts: [{ part_number: 'PART-A', stock: 9, stock_checked: '2026-11-30', short: 53 }],
                not_found: [] }
        : route === '/v1/parts/ordered-together'
            ? { groups: [{ customer: 'Fictional Customer', parts: [{ part_number: 'PART-A', revision: 'B' }], times: 3 }] }
        : route === '/v1/crystal-ball/show-parts'
            ? { opened: true, requested: 2, found: 1 }
        : route === '/v1/modules/open'
            ? { module: 'material_planner', label: 'Material Planner', opened: true }
        : route === '/v1/records/open'
            ? { kind: 'job', module: 'Job Builder', number: '9001', line_number: 2, opened: true }
        : route === '/v1/blankets/query'
            ? { records: [{ part_number: 'PART-A', remaining_unreleased: 45 }], total: 1 }
        : route === '/v1/orders/materials'
            ? { lines: [{ part_number: 'PART-A', quantity: 3 }], total: 1 }
        : route === '/v1/records/timestamps'
            ? timestampsBody.kind === 'part'
                ? { records: [], total: timestampsBody.customer === 'Acme Tooling' ? 2 : 0 }
                : { records: [{ number: 'Q-7', customer: 'Fictional Customer', record_ref: 'quote-1' }], total: 1 }
        : route === '/v1/contacts/query'
            ? contactRequests[contactRequests.length - 1].identities_only
                ? (() => {
                    const name = contactRequests[contactRequests.length - 1].name.trim().toLowerCase();
                    const companies = name === 'unsafe'
                        ? [{ company: 'Unsafe Fictional', contact_code: 'BAD', email: 'private@example.test' }]
                        : name === 'ac' || name === 'acm'
                        ? [{ company: 'Acme Tooling', contact_code: 'ACM', inactive: false }]
                        : name === 'fictional customer'
                            ? [{ company: 'Fictional Customer', contact_code: 'FC', inactive: false }]
                            : [];
                    return {
                        companies,
                        resolution: {
                            status: name === 'ac' ? 'ambiguous' : companies.length ? 'resolved' : 'not_found',
                            customer: name === 'ac' || !companies.length ? null : companies[0].company
                        }
                    };
                })()
                : { companies: [{ company: 'Fictional Customer', email: 'buyer@example.com', contacts: [] }], total: 1 }
            : route === '/v1/documents/show'
                ? { found: true, shown_in_file_explorer: true, file_name: 'QUOTE Q-1.pdf' }
        : route === '/v1/documents/list'
            ? { folder_found: true, files: [{ path: 'SCANS/first article.jpg', openable: true }], other_record_folders: [] }
        : route === '/v1/documents/open'
            ? { opened: true, file_name: 'PART-A.pdf', path: 'DRAWINGS/PART-A.pdf' }
        : route === '/v1/jobs/query'
            ? { api_version: '1', records: [{ part_number: 'PART-A' }], total: 1, truncated: false }
            : route === '/v1/parts/operations'
                ? {
                    api_version: '1',
                    builds: [{
                        build_ref: 'build-1',
                        part_number: 'PART-A',
                        revision: 'B',
                        customer: 'Fictional Customer',
                        steps: [{ position: 1, op_type: 'Saw', description: 'Cut to 1.0 in.' }]
                    }],
                    total: 1
                }
                : route === '/v1/parts/open'
                    ? { opened: true, part_number: 'PART-A', revision: 'B', customer: 'Fictional Customer' }
                    : route === '/v1/parts/edit-step'
                        ? { staged: true, cancelled: false, saved: false, position: 1 }
                        : route === '/v1/material-plans/add-lines'
                            ? { saved: true, plan_name: '2026-49 Material List', added: [{ part_number: 'PART-A' }], skipped: [] }
            : { disconnected: true };
    return {
        ok: true,
        status: 200,
        text: async () => JSON.stringify(result)
    };
};
const token = { isCancellationRequested: false, onCancellationRequested: () => ({ dispose() {} }) };
const smokePromise = (async () => {
    const tool = tools.get_open_erp_highest_quantity_job;
    const nextDueTool = tools.get_open_erp_next_due_po;
    await assert.rejects(() => tool.invoke({}, token), /First select/);
    await commands['edgar.selectExampleDatabase']();
    assert.match(tool.prepareInvocation().confirmationMessages.message.value, /shared with the chat model/);
    const result = await tool.invoke({}, token);
    const payload = JSON.parse(result.content[0].value);
    assert.ok(payload.jobs.length);
    assert.match(payload.quantity_meaning, /not remaining/);
    snapshotConfirmation = undefined;
    await commands['edgar.selectSnapshotDatabase']();
    assert.strictEqual(state.get('edgar.databaseSelection').mode, 'example');
    snapshotConfirmation = 'Use Snapshot';
    await commands['edgar.selectSnapshotDatabase']();
    assert.match(tool.prepareInvocation().confirmationMessages.message.value, /snapshot/);
    const snapshotResult = await tool.invoke({}, token);
    assert.strictEqual(JSON.parse(snapshotResult.content[0].value).database_mode, 'snapshot');
    const dueResult = await nextDueTool.invoke({}, token);
    const duePayload = JSON.parse(dueResult.content[0].value);
    assert.strictEqual(duePayload.database_mode, 'snapshot');
    assert.ok(duePayload.earliest_due_date);
    const businessResult = await tools.query_open_erp_business.invoke({ input: { dataset: 'purchase_orders' } }, token);
    assert.match(tools.query_open_erp_business.prepareInvocation({ input: { dataset: 'purchase_orders' } })
        .confirmationMessages.message.value, /purchase_orders/);
    const businessPayload = JSON.parse(businessResult.content[0].value);
    assert.strictEqual(businessPayload.database_mode, 'snapshot');
    assert.ok(businessPayload.records.length);
    assert.match(tools.query_open_erp_business.prepareInvocation({
        input: { dataset: 'purchase_orders', customer: 'ACM' }
    }).confirmationMessages.message.value, /selected database's Contact Registry/);
    assert.match(tools.query_open_erp_business.prepareInvocation({
        input: { dataset: 'purchase_orders', customer: 'ACM', search_customer_as_entered: true }
    }).confirmationMessages.message.value, /registry differs or is unavailable/);

    inputValues = ['http://127.0.0.1:49152', 'one-time-code'];
    await commands['edgar.connectOpenErpAgentApi']();
    assert.match(pairingWarning, /Time Tracker.*employee names and session times/);
    assert.strictEqual(state.get('edgar.agentApiDatabase'), 'training.sqlite3');
    assert.strictEqual(secrets.get('edgar.agentApiToken'), 'paired-token');
    const jobsTool = tools.query_open_erp_jobs;
    assert.match(jobsTool.prepareInvocation({ input: { filters: { due: 'overdue' } } })
        .confirmationMessages.message.value, /training.sqlite3/);
    const jobsResult = await jobsTool.invoke({ input: { filters: { due: 'overdue' } } }, token);
    assert.strictEqual(JSON.parse(jobsResult.content[0].value).records[0].part_number, 'PART-A');
    const jobsInput = { filters: { customer: 'ACM', status: 'NEW' } };
    await jobsTool.invoke({ input: jobsInput }, token);
    assert.deepStrictEqual(jobsBody.filters, { customer: 'Acme Tooling', status: 'NEW' });
    assert.strictEqual(jobsInput.filters.customer, 'ACM');
    const blanketsTool = tools.query_open_erp_blankets;
    const blanketsInput = { po_number: 'B-100', customer: 'Fictional Customer', record_offset: 0, line_offset: 500 };
    assert.match(blanketsTool.prepareInvocation({ input: blanketsInput }).confirmationMessages.message.value,
        /B-100.*training\.sqlite3.*shared with the chat model/);
    const blanketsResult = await blanketsTool.invoke({ input: blanketsInput }, token);
    assert.strictEqual(JSON.parse(blanketsResult.content[0].value).records[0].remaining_unreleased, 45);
    assert.deepStrictEqual(blanketsBody, blanketsInput);
    const partsTool = tools.get_open_erp_part_operations;
    const partsResult = await partsTool.invoke({ input: { part_number: 'PART-A' } }, token);
    const partBuild = JSON.parse(partsResult.content[0].value).builds[0];
    assert.strictEqual(partBuild.steps[0].description, 'Cut to 1.0 in.');
    const openTool = tools.open_open_erp_part;
    assert.match(openTool.prepareInvocation({ input: partBuild }).confirmationMessages.message.value, /PART-A/);
    const openResult = await openTool.invoke({ input: partBuild }, token);
    assert.strictEqual(JSON.parse(openResult.content[0].value).opened, true);
    const moduleTool = tools.open_open_erp_module;
    assert.match(moduleTool.prepareInvocation({ input: { module: 'material_planner' } })
        .confirmationMessages.message.value, /training\.sqlite3 to Material Planner/);
    const moduleResult = await moduleTool.invoke({ input: { module: 'material_planner' } }, token);
    assert.strictEqual(JSON.parse(moduleResult.content[0].value).opened, true);
    assert.deepStrictEqual(moduleBody, { module: 'material_planner' });
    const recordTool = tools.open_open_erp_record;
    const recordInput = { kind: 'job', number: '9001', release_number: 2, revision: '' };
    assert.match(recordTool.prepareInvocation({ input: recordInput }).confirmationMessages.message.value,
        /open PO 9001 \(release 2, revision \(blank\)\) in Job Builder/);
    const recordResult = await recordTool.invoke({ input: recordInput }, token);
    assert.strictEqual(JSON.parse(recordResult.content[0].value).opened, true);
    assert.deepStrictEqual(recordBody, recordInput);
    const materialsTool = tools.query_open_erp_order_materials;
    const materialsInput = { number: 'PO-10', customer: 'ACM', release_number: 2, offset: 0 };
    assert.match(materialsTool.prepareInvocation({ input: materialsInput }).confirmationMessages.message.value,
        /PO-10.*release 2.*Contact Registry/);
    const materialsResult = await materialsTool.invoke({ input: materialsInput }, token);
    assert.deepStrictEqual(materialsBody, { ...materialsInput, customer: 'Acme Tooling' });
    assert.strictEqual(JSON.parse(materialsResult.content[0].value).lines[0].quantity, 3);

    const timestampsTool = tools.query_open_erp_record_timestamps;
    const timestampsInput = { kind: 'quote', timestamp: 'created_at', last_days: 5, revision: '', limit: null };
    const timestampsConfirmation = timestampsTool.prepareInvocation({ input: timestampsInput })
        .confirmationMessages.message.value;
    assert.match(timestampsConfirmation, /training\.sqlite3/);
    assert.match(timestampsConfirmation, /quote.*created_at.*shared with the chat model/);
    const timestampsResult = await timestampsTool.invoke({ input: timestampsInput }, token);
    const quote = JSON.parse(timestampsResult.content[0].value).records[0];
    assert.deepStrictEqual(timestampsBody, { kind: 'quote', timestamp: 'created_at', last_days: 5, revision: '' });
    const capabilities = state.get('edgar.agentApiCapabilities');
    state.set('edgar.agentApiCapabilities', capabilities.filter((capability) => capability !== 'records.timestamps'));
    await assert.rejects(() => timestampsTool.invoke({ input: timestampsInput }, token), /does not offer this capability/);
    state.set('edgar.agentApiCapabilities', capabilities);
    const partSearch = { kind: 'part', timestamp: 'created_at', last_days: 30, customer: 'ACM' };
    assert.match(timestampsTool.prepareInvocation({ input: partSearch }).confirmationMessages.message.value,
        /Contact Registry.*including inactive/);
    const partResult = JSON.parse((await timestampsTool.invoke({ input: partSearch }, token)).content[0].value);
    assert.strictEqual(partResult.total, 2);
    assert.strictEqual(partResult.edgar_customer_resolution[0].used, 'Acme Tooling');
    assert.deepStrictEqual(contactRequests[contactRequests.length - 1], {
        name: 'ACM', kind: 'customer', include_inactive: true, identities_only: true
    });
    assert.deepStrictEqual(timestampsBody, { ...partSearch, customer: 'Acme Tooling' });
    assert.strictEqual(partSearch.customer, 'ACM');
    for (const customer of ['Ac', 'unknown']) {
        const searchesBefore = timestampRequests.length;
        await assert.rejects(() => timestampsTool.invoke({ input: { kind: 'part', customer } }, token),
            /No customer-filtered search was run/);
        assert.strictEqual(timestampRequests.length, searchesBefore);
    }
    const searchesBeforeDenial = timestampRequests.length;
    contactFailure = true;
    await assert.rejects(() => timestampsTool.invoke({ input: partSearch }, token), /Contact Registry permission denied/);
    contactFailure = false;
    assert.strictEqual(timestampRequests.length, searchesBeforeDenial);
    await assert.rejects(() => timestampsTool.invoke({
        input: { kind: 'part', search_customer_as_entered: 'yes' }
    }, token), /search_customer_as_entered must be a boolean/);
    const literalSearch = { kind: 'part', customer: 'unknown', search_customer_as_entered: true };
    assert.match(timestampsTool.prepareInvocation({ input: literalSearch }).confirmationMessages.message.value,
        /Use customer text as entered/);
    const literalResult = JSON.parse((await timestampsTool.invoke({ input: literalSearch }, token)).content[0].value);
    assert.strictEqual(timestampsBody.customer, 'unknown');
    assert.strictEqual(literalResult.edgar_customer_resolution[0].registry_status, 'not_found');
    assert.strictEqual(literalResult.edgar_customer_resolution[0].mode, 'as_entered');
    assert.ok(!Object.hasOwn(timestampsBody, 'search_customer_as_entered'));
    const contactsBefore = contactRequests.length;
    const timestampsBefore = timestampRequests.length;
    state.set('edgar.agentApiCapabilities', capabilities.filter((capability) => capability !== 'contacts.identities'));
    await assert.rejects(() => timestampsTool.invoke({ input: partSearch }, token), /no customer search was run/);
    await assert.rejects(() => tools.query_open_erp_contacts.invoke({
        input: { name: 'ACM', identities_only: true }
    }, token), /no contact search was run/);
    assert.strictEqual(contactRequests.length, contactsBefore);
    assert.strictEqual(timestampRequests.length, timestampsBefore);
    state.set('edgar.agentApiCapabilities', capabilities);
    const identity = JSON.parse((await tools.query_open_erp_contacts.invoke({
        input: { name: 'ACM', kind: 'customer', include_inactive: true, identities_only: true }
    }, token)).content[0].value);
    assert.strictEqual(identity.companies[0].company, 'Acme Tooling');
    assert.ok(!Object.hasOwn(identity.companies[0], 'email'));
    await assert.rejects(() => tools.query_open_erp_contacts.invoke({
        input: { name: 'unsafe', identities_only: true }
    }, token), /invalid Contact Registry identity response; no results were shared/);
    await recordTool.invoke({ input: { kind: 'quote', ...quote } }, token);
    assert.deepStrictEqual(recordBody, { kind: 'quote', ...quote });
    const draft = { kind: 'quote', number: '', customer: 'Fictional Customer', record_ref: 'draft-1' };
    assert.match(recordTool.prepareInvocation({ input: draft }).confirmationMessages.message.value, /quote \(unnumbered\)/);
    await recordTool.invoke({ input: draft }, token);
    assert.deepStrictEqual(recordBody, draft);
    const togetherTool = tools.get_open_erp_parts_ordered_together;
    const togetherInput = { together: 'due_date', min_orders: 4, customer: 'Fictional Customer', limit: null };
    assert.match(togetherTool.prepareInvocation({ input: togetherInput }).confirmationMessages.message.value,
        /same due date, at least 4 times in 3 years, customer Fictional Customer/);
    const togetherResult = await togetherTool.invoke({ input: togetherInput }, token);
    assert.strictEqual(JSON.parse(togetherResult.content[0].value).groups[0].times, 3);
    assert.deepStrictEqual(togetherBody, { min_orders: 4, together: 'due_date', customer: 'Fictional Customer' });
    const crystalTool = tools.show_open_erp_parts_in_crystal_ball;
    const crystalInput = {
        parts: [
            { customer: 'Fictional Customer', part_number: 'PART-A', revision: 'B' },
            { customer: 'Fictional Customer', part_number: 'PART-B', revision: '' }
        ],
        label: 'parts ordered together'
    };
    assert.match(crystalTool.prepareInvocation({ input: crystalInput }).confirmationMessages.message.value,
        /training\.sqlite3 to Crystal Ball, showing only 2 parts \(PART-A, PART-B\)/);
    const crystalResult = await crystalTool.invoke({ input: crystalInput }, token);
    assert.strictEqual(JSON.parse(crystalResult.content[0].value).found, 1);
    assert.deepStrictEqual(crystalBallBody, crystalInput);
    const numbersTool = tools.get_open_erp_crystal_ball_numbers;
    const numbersInput = { parts: [{ part_number: 'PART-A', revision: '', customer: 'Fictional Customer' }] };
    assert.match(numbersTool.prepareInvocation({ input: numbersInput }).confirmationMessages.message.value,
        /Crystal Ball numbers for PART-A/);
    const numbersResult = await numbersTool.invoke({ input: numbersInput }, token);
    assert.strictEqual(JSON.parse(numbersResult.content[0].value).parts[0].stock, 9);
    assert.deepStrictEqual(numbersBody, numbersInput);
    const codeParts = { parts: [
        { part_number: 'PART-A', customer: 'ACM' },
        { part_number: 'PART-B', customer: 'ACM' }
    ] };
    const previousContacts = contactRequests.length;
    await numbersTool.invoke({ input: codeParts }, token);
    assert.strictEqual(contactRequests.length, previousContacts + 1);
    assert.ok(numbersBody.parts.every((part) => part.customer === 'Acme Tooling'));
    assert.ok(codeParts.parts.every((part) => part.customer === 'ACM'));
    const editTool = tools.propose_open_erp_step_edit;
    const editInput = {
        ...partBuild,
        position: 1,
        current_op_type: 'Saw',
        current_description: 'Cut to 1.0 in.',
        changes: { description: 'Cut to 1.1 in.' }
    };
    assert.match(editTool.prepareInvocation({ input: editInput }).confirmationMessages.message.value,
        /step 1.*Cut to 1\.1 in\..*Save in Part Builder/);
    const editResult = await editTool.invoke({ input: editInput }, token);
    assert.strictEqual(JSON.parse(editResult.content[0].value).saved, false);
    assert.deepStrictEqual(editStepBody.current, { op_type: 'Saw', description: 'Cut to 1.0 in.' });
    assert.deepStrictEqual(editStepBody.changes, { description: 'Cut to 1.1 in.' });
    const planTool = tools.add_open_erp_material_plan_lines;
    const planInput = {
        lines: [
            { po_number: '9001', part_number: 'PART-A', revision: 'B', release_number: 2 },
            { po_number: '9002', part_number: 'PART-B', revision: '', line_number: null }
        ],
        material: '316L 3/4 SQ'
    };
    assert.match(planTool.prepareInvocation({ input: planInput }).confirmationMessages.message.value,
        /\d{4}-\d{2} Material List.*316L 3\/4 SQ.*PO 9001 release 2: PART-A rev B; PO 9002: PART-B rev \(blank\)/);
    const planResult = await planTool.invoke({ input: planInput }, token);
    assert.strictEqual(JSON.parse(planResult.content[0].value).saved, true);
    assert.deepStrictEqual(planBody, {
        lines: [
            { po_number: '9001', part_number: 'PART-A', revision: 'B', release_number: 2 },
            { po_number: '9002', part_number: 'PART-B', revision: '' }
        ],
        material: '316L 3/4 SQ'
    });
    const contactsResult = await tools.query_open_erp_contacts.invoke({ input: { name: 'fict', kind: 'customer' } }, token);
    assert.strictEqual(JSON.parse(contactsResult.content[0].value).companies[0].email, 'buyer@example.com');
    const documentTool = tools.show_open_erp_document;
    const documentInput = { kind: 'quote', number: 'Q-1', customer: 'Fictional Customer' };
    assert.match(documentTool.prepareInvocation({ input: documentInput }).confirmationMessages.message.value,
        /saved quote Q-1 for Fictional Customer.*File Explorer/);
    assert.strictEqual(JSON.parse((await documentTool.invoke({ input: documentInput }, token)).content[0].value).found, true);
    assert.deepStrictEqual(documentBody, documentInput);
    const listTool = tools.list_open_erp_documents;
    const listInput = { kind: 'job', number: '9002', job_ref: 'job-1', customer: 'Fictional Customer', subfolder: 'SCANS' };
    assert.match(listTool.prepareInvocation({ input: listInput }).confirmationMessages.message.value,
        /^Read the file names, dates and sizes in the document folder of job job-1 on PO 9002 \(customer Fictional Customer\), subfolder SCANS from .*shared with the chat model\.$/);
    const listResult = JSON.parse((await listTool.invoke({ input: listInput }, token)).content[0].value);
    assert.strictEqual(listResult.files[0].openable, true);
    assert.deepStrictEqual(documentListBody, listInput);
    const openDocumentTool = tools.open_open_erp_document;
    const openDocumentInput = {
        kind: 'part', build_ref: 'build-1', part_number: 'PART-A', revision: '', customer: 'Fictional Customer',
        path: 'DRAWINGS/PART-A.pdf', line_number: null
    };
    assert.match(openDocumentTool.prepareInvocation({ input: openDocumentInput }).confirmationMessages.message.value,
        /open DRAWINGS\/PART-A\.pdf from the document folder of part PART-A revision \(blank\) for Fictional Customer with this computer's default program/);
    assert.strictEqual(JSON.parse((await openDocumentTool.invoke({ input: openDocumentInput }, token)).content[0].value).opened, true);
    const { line_number: _unused, ...sentDocumentInput } = openDocumentInput;
    assert.deepStrictEqual(documentOpenBody, sentDocumentInput);
    await commands['edgar.disconnectOpenErpAgentApi']();
    assert.strictEqual(secrets.has('edgar.agentApiToken'), false);

    const supplierTool = tools.open_supplier_part_page;
    const supplierInput = { input: { supplier: 'mmc', supplier_part: '9083K47' } };
    assert.match(supplierTool.prepareInvocation(supplierInput).confirmationMessages.message,
        /https:\/\/www\.mcmaster\.com\/9083K47\//);
    const supplierResult = JSON.parse((await supplierTool.invoke(supplierInput)).content[0].value);
    assert.strictEqual(supplierResult.opened, true);
    assert.deepStrictEqual(openedUrls, ['https://www.mcmaster.com/9083K47/']);
    await assert.rejects(() => supplierTool.invoke({ input: { supplier: 'Uline', supplier_part: 'S-1' } }),
        /edgar\.supplierLinks/);
    await assert.rejects(() => supplierTool.invoke({ input: { supplier: 'MMC', supplier_part: '9083K47 >> 6FT' } }),
        /single supplier part number/);
    await assert.rejects(() => supplierTool.invoke({ input: { supplier: 'Evil', supplier_part: 'X1' } }),
        /https:\/\//);
    assert.strictEqual(openedUrls.length, 1);

    const guideTool = tools.get_open_erp_screen_guide;
    const guideManifest = require(path.join(__dirname, '..', 'package.json')).contributes.languageModelTools
        .find((tool) => tool.name === 'get_open_erp_screen_guide');
    for (const module of guideManifest.inputSchema.properties.module.enum) {
        const guide = (await guideTool.invoke({ input: { module } })).content[0].value;
        assert.match(guide, /^# \S/, `${module} guide should start with a title`);
    }
    assert.match(guideTool.prepareInvocation({ input: { module: 'po_builder' } }).invocationMessage, /PO Builder/);
    for (const module of ['employee_registry', '../package', '_template']) {
        await assert.rejects(() => guideTool.invoke({ input: { module } }), /Employee Registry is not covered/);
    }

    const emailTool = tools.draft_email_in_gmail;
    const emailInput = {
        input: {
            to: ['buyer@example.com'],
            cc: ['sales@example.com'],
            subject: 'Quote Q-1',
            body: 'Hi,\r\nQuote & drawing attached.'
        }
    };
    assert.match(emailTool.prepareInvocation(emailInput).confirmationMessages.message.value,
        /not sent.*To: buyer@example\.com\nCc: sales@example\.com\nSubject: Quote Q-1\n\nHi,\nQuote & drawing/s);
    const emailResult = JSON.parse((await emailTool.invoke(emailInput)).content[0].value);
    assert.strictEqual(emailResult.sent, false);
    const gmailUrl = new URL(openedUrls[1]);
    assert.strictEqual(gmailUrl.origin + gmailUrl.pathname, 'https://mail.google.com/mail/');
    assert.strictEqual(gmailUrl.searchParams.get('view'), 'cm');
    assert.strictEqual(gmailUrl.searchParams.get('to'), 'buyer@example.com');
    assert.strictEqual(gmailUrl.searchParams.get('cc'), 'sales@example.com');
    assert.strictEqual(gmailUrl.searchParams.get('body'), 'Hi,\nQuote & drawing attached.');
    assert.strictEqual(gmailUrl.searchParams.get('authuser'), 'me@example.com');
    await assert.rejects(() => emailTool.invoke({ input: { to: ['a@example.com, b@example.com'], subject: 'x', body: '' } }),
        /not a single email address/);
    await assert.rejects(() => emailTool.invoke({ input: { to: ['a@example.com'], subject: 'x\nBcc: b@example.com', body: '' } }),
        /single line/);
    await assert.rejects(() => emailTool.invoke({ input: { to: ['a@example.com'], subject: 'x', body: 'y'.repeat(9000) } }),
        /too long/);
    assert.strictEqual(openedUrls.length, 2);

    global.fetch = originalFetch;
    console.log('Extension selection and tool invocation passed.');
})();
smokePromise.catch((error) => {
    global.fetch = originalFetch;
    console.error(error);
    process.exitCode = 1;
});
module.exports = smokePromise;
