'use strict';

const vscode = require('vscode');
const path = require('path');
const fs = require('fs/promises');
const { execFile } = require('child_process');
const { promisify } = require('util');

const executeFile = promisify(execFile);
const databaseKey = 'edgar.exampleDatabase';
const selectionKey = 'edgar.databaseSelection';
const agentApiEndpointKey = 'edgar.agentApiEndpoint';
const agentApiDatabaseKey = 'edgar.agentApiDatabase';
const agentApiTokenKey = 'edgar.agentApiToken';
const agentApiCapabilitiesKey = 'edgar.agentApiCapabilities';

function runQuery(query, selection, token, input) {
    const script = path.join(__dirname, 'erp_queries.py');
    const python = process.platform === 'win32' ? 'python' : 'python3';
    const controller = new AbortController();
    const subscription = token.onCancellationRequested(() => controller.abort());
    if (token.isCancellationRequested) {
        controller.abort();
    }
    const args = [script, query, selection.mode, selection.path];
    if (query === 'business') {
        args.push(JSON.stringify(input));
    }
    return executeFile(python, args, {
        encoding: 'utf8',
        timeout: 30000,
        maxBuffer: 1024 * 1024,
        signal: controller.signal
    }).then(({ stdout }) => JSON.parse(stdout)).catch((error) => {
        if (token.isCancellationRequested) {
            throw new vscode.CancellationError();
        }
        const detail = error.stderr ? error.stderr.trim() : error.message;
        throw new Error(`Edgar could not read the selected database: ${detail}`);
    }).finally(() => subscription.dispose());
}

async function selectDatabase(context, mode) {
    const snapshot = mode === 'snapshot';
    const selected = await vscode.window.showOpenDialog({
        canSelectMany: false,
        canSelectFiles: true,
        canSelectFolders: false,
        openLabel: snapshot ? 'Select live-data snapshot' : 'Select example database',
        filters: { 'SQLite databases': ['sqlite3', 'sqlite', 'db'] }
    });
    if (!selected) {
        return;
    }
    if (selected[0].scheme !== 'file') {
        throw new Error('Choose a local database file.');
    }
    if (snapshot) {
        const answer = await vscode.window.showWarningMessage(
            'This file may contain private business and employee data. Edgar will send matching job details to your chat model. Select only a separate snapshot, not the live database.',
            { modal: true },
            'Use Snapshot'
        );
        if (answer !== 'Use Snapshot') {
            return;
        }
    }
    await context.globalState.update(selectionKey, { mode, path: selected[0].fsPath });
    vscode.window.showInformationMessage(snapshot
        ? 'Edgar selected the live-data snapshot. It will be opened read-only.'
        : 'Edgar selected the example database. Its example marker is checked each time the tool runs.');
}

function getSelection(context) {
    return context.globalState.get(selectionKey) ||
        (context.globalState.get(databaseKey) && { mode: 'example', path: context.globalState.get(databaseKey) });
}

function validateAgentApiEndpoint(value) {
    let endpoint;
    try {
        endpoint = new URL(value);
    } catch {
        throw new Error('Enter the local endpoint shown in Open ERP, such as http://127.0.0.1:49152.');
    }
    if (endpoint.protocol !== 'http:' || endpoint.hostname !== '127.0.0.1' ||
        !endpoint.port || endpoint.username || endpoint.password ||
        (endpoint.pathname !== '/' && endpoint.pathname !== '') || endpoint.search || endpoint.hash) {
        throw new Error('Use only the http://127.0.0.1:<port> endpoint shown in Open ERP.');
    }
    return endpoint.origin;
}

async function agentApiRequest(endpoint, route, payload, token) {
    const response = await fetch(`${endpoint}${route}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: `Bearer ${token}` } : {})
        },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(30000)
    });
    const text = await response.text();
    if (text.length > 1024 * 1024) {
        throw new Error('Open ERP returned a response that was too large.');
    }
    let result;
    try {
        result = JSON.parse(text);
    } catch {
        throw new Error('Open ERP returned an invalid response.');
    }
    if (!response.ok) {
        const error = new Error(result.error?.message || `Open ERP returned HTTP ${response.status}.`);
        error.status = response.status;
        throw error;
    }
    if (!result || typeof result !== 'object' || Array.isArray(result)) {
        throw new Error('Open ERP returned an invalid response.');
    }
    return result;
}

async function connectAgentApi(context) {
    if (await context.secrets.get(agentApiTokenKey)) {
        vscode.window.showInformationMessage('Edgar is already connected. Disconnect before pairing another session.');
        return;
    }
    const endpointInput = await vscode.window.showInputBox({
        title: 'Connect Edgar to Open ERP',
        prompt: 'Enter the local endpoint displayed in Open ERP > Database > Agent API',
        placeHolder: 'http://127.0.0.1:49152',
        ignoreFocusOut: true
    });
    if (!endpointInput) {
        return;
    }
    const endpoint = validateAgentApiEndpoint(endpointInput.trim());
    const code = await vscode.window.showInputBox({
        title: 'Pair with Open ERP',
        prompt: 'Enter the one-time pairing code shown in Open ERP',
        password: true,
        ignoreFocusOut: true
    });
    if (!code) {
        return;
    }
    const answer = await vscode.window.showWarningMessage(
        'Edgar will receive permitted Open ERP records when you approve a read, including record identifiers ' +
        'and timestamps and, for Time Tracker, permitted employee names and session times. ' +
        'Confirm in Open ERP that its displayed database is your training snapshot, not the live database. ' +
        'Results are sent to your selected chat model.',
        { modal: true },
        'Pair with Open ERP'
    );
    if (answer !== 'Pair with Open ERP') {
        return;
    }

    const paired = await agentApiRequest(endpoint, '/v1/pair', { code: code.trim() });
    if (paired.api_version !== '1' || typeof paired.access_token !== 'string' ||
        !Array.isArray(paired.capabilities) || !paired.capabilities.includes('jobs.query') ||
        typeof paired.database_name !== 'string') {
        throw new Error('Open ERP returned an unsupported pairing response.');
    }
    try {
        await context.globalState.update(agentApiEndpointKey, endpoint);
        await context.globalState.update(agentApiDatabaseKey, paired.database_name);
        await context.globalState.update(agentApiCapabilitiesKey, paired.capabilities);
        await context.secrets.store(agentApiTokenKey, paired.access_token);
    } catch (error) {
        await context.secrets.delete(agentApiTokenKey);
        await context.globalState.update(agentApiEndpointKey, undefined);
        await context.globalState.update(agentApiDatabaseKey, undefined);
        await context.globalState.update(agentApiCapabilitiesKey, undefined);
        try {
            await agentApiRequest(endpoint, '/v1/disconnect', {}, paired.access_token);
        } catch {
            vscode.window.showErrorMessage(
                'Pairing succeeded but Edgar could not save the connection. Stop the Agent API in Open ERP.'
            );
        }
        throw error;
    }
    vscode.window.showInformationMessage(`Edgar connected to ${paired.database_name} for read-only Open ERP queries.`);
}

async function disconnectAgentApi(context) {
    const endpoint = context.globalState.get(agentApiEndpointKey);
    const token = await context.secrets.get(agentApiTokenKey);
    if (!endpoint || !token) {
        await context.secrets.delete(agentApiTokenKey);
        await context.globalState.update(agentApiEndpointKey, undefined);
        await context.globalState.update(agentApiDatabaseKey, undefined);
        await context.globalState.update(agentApiCapabilitiesKey, undefined);
        vscode.window.showInformationMessage(
            'Edgar has no saved Agent API connection. Stop the API in Open ERP if its listener is still active.'
        );
        return;
    }
    try {
        await agentApiRequest(endpoint, '/v1/disconnect', {}, token);
        vscode.window.showInformationMessage('Edgar disconnected from the Open ERP Agent API.');
    } catch (error) {
        vscode.window.showErrorMessage(
            `Edgar cleared its local connection, but Open ERP could not be notified: ${error.message}. ` +
            'Stop the Agent API in Open ERP to revoke the session.'
        );
    } finally {
        await context.secrets.delete(agentApiTokenKey);
        await context.globalState.update(agentApiEndpointKey, undefined);
        await context.globalState.update(agentApiDatabaseKey, undefined);
        await context.globalState.update(agentApiCapabilitiesKey, undefined);
    }
}

function describeOpenErpRecord(input) {
    const builder = { po: 'PO Builder', quote: 'Quote Builder', invoice: 'Invoice Builder', job: 'Job Builder' };
    const kind = { po: 'PO', quote: 'quote', invoice: 'invoice', job: 'PO' }[input.kind] || input.kind;
    const details = [
        input.customer && `customer ${input.customer}`,
        input.release_number && `release ${input.release_number}`,
        input.line_number && `line ${input.line_number}`,
        input.part_number && `part ${input.part_number}`,
        typeof input.revision === 'string' && `revision ${input.revision || '(blank)'}`
    ].filter(Boolean);
    return `${kind} ${input.number || '(unnumbered)'}${details.length ? ` (${details.join(', ')})` : ''} ` +
        `in ${builder[input.kind] || 'its builder'}`;
}

function describeDocumentFolder(input) {
    if (input.kind === 'customer') {
        return `customer ${input.customer}`;
    }
    if (input.kind === 'part') {
        return `part ${input.part_number} revision ${input.revision || '(blank)'} for ${input.customer}`;
    }
    const details = [
        input.customer && `customer ${input.customer}`,
        input.release_number && `release ${input.release_number}`,
        input.line_number && `line ${input.line_number}`,
        input.part_number && `part ${input.part_number}`,
        typeof input.revision === 'string' && `revision ${input.revision || '(blank)'}`
    ].filter(Boolean);
    const record = input.kind === 'job'
        ? `${input.job_ref ? `job ${input.job_ref}` : 'the job'} on PO ${input.number}`
        : `PO ${input.number}`;
    return `${record}${details.length ? ` (${details.join(', ')})` : ''}`;
}

const documentFolderKeys = [
    'build_ref', 'number', 'customer', 'release_number', 'line_number', 'part_number', 'revision', 'record_ref', 'job_ref'
];

function documentFolderPayload(input, extraKey) {
    const body = { kind: input.kind };
    for (const key of [...documentFolderKeys, extraKey]) {
        if (input[key] !== undefined && input[key] !== null) {
            body[key] = input[key];
        }
    }
    return body;
}

const openErpModuleLabels = {
    part_builder: 'Part Builder',
    quote_builder: 'Quote Builder',
    po_builder: 'PO Builder',
    job_traveler: 'Job Builder',
    inspection_front_end: 'Quality Builder',
    invoicing: 'Invoice Builder',
    master_schedule: 'Master Schedule',
    crystal_ball: 'Crystal Ball',
    material_planner: 'Material Planner',
    time_tracker: 'Time Tracker',
    customer_registry: 'Contact Registry',
    sales: 'Sales',
    expense_tracker: 'Expense Tracker',
    finance: 'Finance',
    metrology_library: 'Metrology Library',
    material_certificates: 'Material Certificates',
    tooling_library: 'Tooling Library'
};

const screenGuideLabels = { open_erp: 'Open ERP main window', ...openErpModuleLabels };

async function readScreenGuide(extensionPath, module) {
    if (!Object.hasOwn(screenGuideLabels, module)) {
        throw new Error('Choose open_erp or an Open ERP module id; Employee Registry is not covered.');
    }
    return fs.readFile(path.join(extensionPath, 'guide', `${module}.md`), 'utf8');
}

function customerTargets(input, scope) {
    if (scope === 'customer') {
        return [input];
    }
    if (scope === 'filters') {
        return input.filters && typeof input.filters === 'object' && !Array.isArray(input.filters)
            ? [input.filters] : [];
    }
    if (scope === 'parts') {
        return Array.isArray(input.parts)
            ? input.parts.filter((part) => part && typeof part === 'object' && !Array.isArray(part)) : [];
    }
    return [];
}

function hasCustomer(input, scope) {
    return customerTargets(input, scope).some((item) =>
        typeof item.customer === 'string' && item.customer.trim());
}

function identityResponse(lookup) {
    const resolution = lookup && lookup.resolution;
    const companies = lookup && lookup.companies;
    const onlyKeys = (value, allowed) => value && typeof value === 'object' && !Array.isArray(value) &&
        Object.keys(value).every((key) => allowed.includes(key));
    if (!onlyKeys(lookup, ['api_version', 'request', 'scope', 'companies', 'total', 'truncated', 'resolution']) ||
        (Object.hasOwn(lookup, 'request') && !onlyKeys(lookup.request, ['name', 'kind', 'include_inactive', 'identities_only'])) ||
        !onlyKeys(resolution, ['status', 'customer']) || !['resolved', 'ambiguous', 'not_found'].includes(resolution.status) ||
        !Array.isArray(companies) || !companies.every((company) =>
            onlyKeys(company, ['company', 'contact_code', 'inactive', 'match']) &&
            typeof company.company === 'string' && typeof company.contact_code === 'string')) {
        throw new Error('Open ERP returned an invalid Contact Registry identity response; no results were shared.');
    }
    if (resolution.status === 'resolved' &&
        (typeof resolution.customer !== 'string' || !resolution.customer.trim() ||
         !companies.some((company) => company.company === resolution.customer))) {
        throw new Error('Open ERP returned an invalid customer identity; no results were shared.');
    }
    return { resolution, companies };
}

function checkedCustomer(lookup, name, asEntered) {
    const { resolution, companies } = identityResponse(lookup);
    if (resolution.status !== 'resolved' && !asEntered) {
        const choices = companies.map((company) => ({
            name: company.company, code: company.contact_code, inactive: company.inactive
        }));
        throw new Error(
            `Contact Registry could not uniquely identify customer ${JSON.stringify(name)}. ` +
            `Possible matches: ${JSON.stringify(choices)}${lookup.truncated ? ' (more matches exist)' : ''}. ` +
            'No customer-filtered search was run; ask which customer or whether to search the text as entered.'
        );
    }
    const used = asEntered ? name : resolution.customer;
    return {
        used,
        details: {
            requested: name, used, registry_status: resolution.status,
            mode: asEntered ? 'as_entered' : 'registry_name',
            note: 'Searches use saved customer text; alternate or historical names may be missed.'
        }
    };
}

function registerAgentApiTool(context, {
    name, route, capability, title, invocationMessage, describe, payload, confirmationMessage,
    customerScope, timeoutMs = 30000
}) {
    return vscode.lm.registerTool(name, {
        prepareInvocation(options) {
            const database = context.globalState.get(agentApiDatabaseKey) || 'the paired Open ERP database';
            const message = new vscode.MarkdownString();
            message.appendText(
                confirmationMessage
                    ? confirmationMessage(options.input || {}, database)
                    : `Read ${describe(options.input || {})} from ${database}? Results will be shared with the chat model.`
            );
            if (hasCustomer(options.input || {}, customerScope)) {
                message.appendText(' First check customer names and codes in the Contact Registry, including inactive customers.');
                if (options.input.search_customer_as_entered === true) {
                    message.appendText(
                        ' Use customer text as entered even if the registry differs; some searches match substrings.'
                    );
                }
            }
            return { invocationMessage, confirmationMessages: { title, message } };
        },
        async invoke(options, token) {
            const endpoint = context.globalState.get(agentApiEndpointKey);
            const accessToken = await context.secrets.get(agentApiTokenKey);
            if (!endpoint || !accessToken) {
                throw new Error('Connect Edgar to the Open ERP Agent API first using the Command Palette.');
            }
            const capabilities = context.globalState.get(agentApiCapabilitiesKey);
            if (Array.isArray(capabilities) && !capabilities.includes(capability)) {
                throw new Error(
                    'The paired Open ERP does not offer this capability. Update and restart Open ERP, then reconnect Edgar.'
                );
            }
            const input = options.input || {};
            if (customerScope && input.search_customer_as_entered !== undefined &&
                typeof input.search_customer_as_entered !== 'boolean') {
                throw new Error('search_customer_as_entered must be a boolean.');
            }
            if (name === 'query_open_erp_contacts') {
                if (input.identities_only !== undefined && typeof input.identities_only !== 'boolean') {
                    throw new Error('identities_only must be a boolean.');
                }
                if (input.identities_only && (!Array.isArray(capabilities) || !capabilities.includes('contacts.identities'))) {
                    throw new Error(
                        'The paired Open ERP cannot safely return company identities only. ' +
                        'Update and restart Open ERP, then reconnect Edgar; no contact search was run.'
                    );
                }
            }
            const cancellation = new AbortController();
            const subscription = token.onCancellationRequested(() => cancellation.abort());
            const timeout = setTimeout(() => cancellation.abort(), timeoutMs);
            try {
                const post = async (requestRoute, requestBody) => {
                    const response = await fetch(`${endpoint}${requestRoute}`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            Authorization: `Bearer ${accessToken}`
                        },
                        body: JSON.stringify(requestBody),
                        signal: cancellation.signal
                    });
                    const text = await response.text();
                    if (text.length > 1024 * 1024) {
                        throw new Error('Open ERP returned a response that was too large.');
                    }
                    let result;
                    try {
                        result = JSON.parse(text);
                    } catch {
                        throw new Error('Open ERP returned an invalid response.');
                    }
                    if (!response.ok) {
                        if (response.status === 401) {
                            await context.secrets.delete(agentApiTokenKey);
                            throw new Error(
                                'The API session expired or was disconnected. Restart Agent API in Open ERP, then connect Edgar again.'
                            );
                        }
                        throw new Error(result?.error?.message || `Open ERP returned HTTP ${response.status}.`);
                    }
                    if (!result || typeof result !== 'object' || Array.isArray(result)) {
                        throw new Error('Open ERP returned an invalid response.');
                    }
                    return result;
                };
                const body = payload(input);
                if (customerScope === 'filters' && body.filters && typeof body.filters === 'object') {
                    body.filters = { ...body.filters };
                }
                const resolutions = [];
                if (hasCustomer(body, customerScope)) {
                    if (!Array.isArray(capabilities) || !capabilities.includes('contacts.identities')) {
                        throw new Error(
                            'The paired Open ERP cannot check customer names in the Contact Registry. ' +
                            'Update and restart Open ERP, then reconnect Edgar; no customer search was run.'
                        );
                    }
                    const checked = new Map();
                    for (const target of customerTargets(body, customerScope)) {
                        if (typeof target.customer !== 'string' || !target.customer.trim()) {
                            continue;
                        }
                        const original = target.customer;
                        const key = original.trim().toLowerCase();
                        if (!checked.has(key)) {
                            const lookup = await post('/v1/contacts/query', {
                                name: original, kind: 'customer', include_inactive: true, identities_only: true
                            });
                            const entry = checkedCustomer(lookup, original, input.search_customer_as_entered === true);
                            checked.set(key, entry);
                            resolutions.push(entry.details);
                        }
                        target.customer = checked.get(key).used;
                    }
                }
                const result = await post(route, body);
                if (name === 'query_open_erp_contacts' && input.identities_only === true) {
                    identityResponse(result);
                }
                if (resolutions.length) {
                    result.edgar_customer_resolution = resolutions;
                }
                return new vscode.LanguageModelToolResult([
                    new vscode.LanguageModelTextPart(JSON.stringify(result))
                ]);
            } catch (error) {
                if (token.isCancellationRequested) {
                    throw new vscode.CancellationError();
                }
                if (error.name === 'AbortError' && !token.isCancellationRequested) {
                    throw new Error('The Open ERP Agent API request timed out.');
                }
                throw error;
            } finally {
                clearTimeout(timeout);
                subscription.dispose();
            }
        }
    });
}

// Matches Open ERP's weekly plan name: ISO year and week of the local date, e.g. "2026-49 Material List".
function weeklyPlanName(now) {
    const day = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
    day.setUTCDate(day.getUTCDate() + 4 - (day.getUTCDay() || 7));
    const yearStart = new Date(Date.UTC(day.getUTCFullYear(), 0, 1));
    const week = Math.ceil(((day - yearStart) / 86400000 + 1) / 7);
    return `${day.getUTCFullYear()}-${String(week).padStart(2, '0')} Material List`;
}

// Only suppliers the user lists in settings can be opened, so text in records can't send the browser elsewhere.
function supplierPartUrl(input) {
    const supplier = String(input.supplier || '').trim();
    const part = String(input.supplier_part || '').trim();
    if (!/^[A-Za-z0-9][A-Za-z0-9._\-/]{0,63}$/.test(part)) {
        throw new Error('Use a single supplier part number made of letters, digits, dots, dashes or slashes.');
    }
    const links = vscode.workspace.getConfiguration('edgar').get('supplierLinks') || {};
    const key = Object.keys(links).find((name) => name.trim().toLowerCase() === supplier.toLowerCase());
    if (!key) {
        throw new Error(
            `Edgar has no web address for supplier "${supplier}". Known suppliers: ` +
            `${Object.keys(links).join(', ') || 'none'}. Add it under the edgar.supplierLinks setting.`
        );
    }
    const template = String(links[key]);
    let url;
    try {
        url = new URL(template.replaceAll('{part}', encodeURIComponent(part)));
    } catch {
        throw new Error(`The edgar.supplierLinks address for "${key}" is not a valid web address.`);
    }
    if (url.protocol !== 'https:' || !template.includes('{part}')) {
        throw new Error(`The edgar.supplierLinks address for "${key}" must start with https:// and contain {part}.`);
    }
    return { supplier: key, part, url: url.toString() };
}

const emailAddressPattern = /^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$/;
const maxGmailUrlLength = 8000;

function emailList(value, field) {
    const list = (Array.isArray(value) ? value : []).map((item) => String(item).trim()).filter(Boolean);
    for (const address of list) {
        if (address.length > 254 || !emailAddressPattern.test(address)) {
            throw new Error(`"${address}" in ${field} is not a single email address like name@example.com.`);
        }
    }
    return list;
}

// Gmail's compose link can't attach files or send; the person reviews the draft in Gmail and clicks Send.
function gmailDraft(input) {
    const to = emailList(input.to, 'to');
    const cc = emailList(input.cc, 'cc');
    const bcc = emailList(input.bcc, 'bcc');
    if (!to.length) {
        throw new Error('Add at least one recipient email address.');
    }
    if (to.length + cc.length + bcc.length > 20) {
        throw new Error('Use at most 20 recipients in total.');
    }
    const subject = String(input.subject || '').trim();
    if (/[\r\n]/.test(subject) || subject.length > 200) {
        throw new Error('The subject must be a single line of at most 200 characters.');
    }
    const body = String(input.body || '').replace(/\r\n?/g, '\n');
    const params = [['view', 'cm'], ['fs', '1'], ['to', to.join(',')]];
    if (cc.length) {
        params.push(['cc', cc.join(',')]);
    }
    if (bcc.length) {
        params.push(['bcc', bcc.join(',')]);
    }
    params.push(['su', subject], ['body', body]);
    const account = String(vscode.workspace.getConfiguration('edgar').get('gmailAccount') || '').trim();
    if (account) {
        if (!emailAddressPattern.test(account)) {
            throw new Error('The edgar.gmailAccount setting must be a single email address.');
        }
        params.push(['authuser', account]);
    }
    const url = 'https://mail.google.com/mail/?' +
        params.map(([key, value]) => `${key}=${encodeURIComponent(value)}`).join('&');
    if (url.length > maxGmailUrlLength) {
        throw new Error('The email is too long to open as a Gmail draft. Shorten the body and try again.');
    }
    return { to, cc, bcc, subject, body, account, url };
}

function activate(context) {
    function registerReadTool(name, query, subject) {
        return vscode.lm.registerTool(name, {
            prepareInvocation(options) {
                const selection = getSelection(context);
                const message = new vscode.MarkdownString();
                message.appendText(
                    `Read the selected ${selection ? selection.mode : 'database'} for ${subject}? ` +
                    'The resulting details will be shared with the chat model.'
                );
                if (query === 'business') {
                    message.appendText(` Filters: ${JSON.stringify(options.input)}`);
                    if (typeof options.input?.customer === 'string' && options.input.customer.trim()) {
                        message.appendText(
                            ' First check names and codes in the selected database\'s Contact Registry, including inactive customers.'
                        );
                        if (options.input.search_customer_as_entered === true) {
                            message.appendText(' Use customer text as entered even if the registry differs or is unavailable.');
                        }
                    }
                }
                return {
                    invocationMessage: `Finding ${subject}`,
                    confirmationMessages: {
                        title: `Read Open ERP ${subject}`,
                        message
                    }
                };
            },
            async invoke(options, token) {
                const selection = getSelection(context);
                if (!selection || !['example', 'snapshot'].includes(selection.mode) || typeof selection.path !== 'string') {
                    throw new Error('First select an example database or live-data snapshot using an Edgar command.');
                }
                const result = await runQuery(query, selection, token, options.input);
                return new vscode.LanguageModelToolResult([
                    new vscode.LanguageModelTextPart(JSON.stringify(result))
                ]);
            }
        });
    }
    context.subscriptions.push(
        vscode.commands.registerCommand('edgar.selectExampleDatabase', () => selectDatabase(context, 'example')),
        vscode.commands.registerCommand('edgar.selectSnapshotDatabase', () => selectDatabase(context, 'snapshot')),
        vscode.commands.registerCommand('edgar.connectOpenErpAgentApi', async () => {
            try {
                await connectAgentApi(context);
            } catch (error) {
                vscode.window.showErrorMessage(`Edgar could not connect to Open ERP: ${error.message}`);
            }
        }),
        vscode.commands.registerCommand('edgar.disconnectOpenErpAgentApi', () => disconnectAgentApi(context)),
        registerReadTool('get_open_erp_highest_quantity_job', 'highest_job', 'unfinished jobs'),
        registerReadTool('get_open_erp_next_due_po', 'next_due_po', 'purchase orders awaiting delivery'),
        registerReadTool('query_open_erp_business', 'business', 'filtered business records'),
        registerAgentApiTool(context, {
            name: 'query_open_erp_jobs',
            route: '/v1/jobs/query',
            capability: 'jobs.query',
            title: 'Read Open ERP jobs',
            invocationMessage: 'Querying Open ERP jobs and schedule',
            customerScope: 'filters',
            describe: (input) => `job and schedule data (filters: ${JSON.stringify(input.filters || {})})`,
            payload: (input) => ({
                filters: input.filters || {},
                ...(input.group_by ? { group_by: input.group_by } : {})
            })
        }),
        registerAgentApiTool(context, {
            name: 'query_open_erp_blankets',
            route: '/v1/blankets/query',
            capability: 'blankets.query',
            title: 'Read Open ERP blanket releases',
            invocationMessage: 'Reconciling Open ERP blanket releases',
            customerScope: 'customer',
            describe: (input) => `blanket releases and quantities (search: ${JSON.stringify(input)})`,
            payload: (input) => ({
                po_number: input.po_number,
                ...(typeof input.customer === 'string' ? { customer: input.customer } : {}),
                ...(input.record_offset != null ? { record_offset: input.record_offset } : {}),
                ...(input.line_offset != null ? { line_offset: input.line_offset } : {})
            })
        }),
        registerAgentApiTool(context, {
            name: 'query_open_erp_order_materials',
            route: '/v1/orders/materials',
            capability: 'orders.materials',
            title: 'Read Open ERP PO materials',
            invocationMessage: 'Reading saved PO lines and Part Builder materials',
            customerScope: 'customer',
            describe: (input) => `saved lines and recorded materials for PO ${input.number}` +
                (input.release_number ? `, release ${input.release_number}` : '') +
                (input.customer ? `, customer ${input.customer}` : ''),
            payload: (input) => ({
                number: input.number,
                ...(typeof input.customer === 'string' ? { customer: input.customer } : {}),
                ...(input.release_number != null ? { release_number: input.release_number } : {}),
                ...(input.offset != null ? { offset: input.offset } : {})
            })
        }),
        registerAgentApiTool(context, {
            name: 'query_open_erp_record_timestamps',
            route: '/v1/records/timestamps',
            capability: 'records.timestamps',
            title: 'Read Open ERP record timestamps',
            invocationMessage: 'Searching Open ERP record timestamps',
            customerScope: 'customer',
            describe: (input) => `${input.kind || 'selected'} record timestamps (search: ${JSON.stringify(input)})`,
            payload: (input) => {
                const body = {};
                for (const key of [
                    'kind', 'timestamp', 'date_from', 'date_to', 'last_days', 'order', 'limit', 'offset',
                    'number', 'customer', 'part_number', 'revision', 'name', 'employee'
                ]) {
                    if (input[key] !== undefined && input[key] !== null) {
                        body[key] = input[key];
                    }
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'get_open_erp_part_operations',
            route: '/v1/parts/operations',
            capability: 'parts.operations',
            title: 'Read Open ERP part operations',
            invocationMessage: 'Reading Open ERP Part Builder steps',
            customerScope: 'customer',
            describe: (input) => `Part Builder steps for ${JSON.stringify(input.part_number || '')}`,
            payload: (input) => {
                const body = { part_number: input.part_number };
                if (typeof input.revision === 'string') {
                    body.revision = input.revision;
                }
                if (input.customer) {
                    body.customer = input.customer;
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'open_open_erp_part',
            route: '/v1/parts/open',
            capability: 'parts.open',
            title: 'Open this part in Open ERP',
            invocationMessage: 'Opening the part in Part Builder',
            timeoutMs: 130000,
            confirmationMessage: (input, database) =>
                `Switch ${database} to Part Builder on ${input.part_number} ` +
                `(revision ${input.revision || '(blank)'}, customer ${input.customer})? ` +
                'Part Builder may prompt before discarding unsaved changes.',
            describe: (input) =>
                `Open Part Builder on ${input.part_number || 'the requested part'} ` +
                `(revision ${input.revision || '(blank)'}, customer ${input.customer || 'unspecified'})`,
            payload: (input) => ({
                build_ref: input.build_ref,
                part_number: input.part_number,
                revision: input.revision,
                customer: input.customer
            })
        }),
        registerAgentApiTool(context, {
            name: 'open_open_erp_module',
            route: '/v1/modules/open',
            capability: 'modules.open',
            title: 'Open an Open ERP module',
            invocationMessage: 'Switching Open ERP to the module',
            timeoutMs: 130000,
            confirmationMessage: (input, database) =>
                `Switch ${database} to ${openErpModuleLabels[input.module] || input.module}? ` +
                'Nothing is changed, and work open in other modules stays as it is.',
            describe: (input) => `Open ${openErpModuleLabels[input.module] || input.module}`,
            payload: (input) => ({ module: input.module })
        }),
        registerAgentApiTool(context, {
            name: 'open_open_erp_record',
            route: '/v1/records/open',
            capability: 'records.open',
            title: 'Open an Open ERP record',
            invocationMessage: 'Opening the record in Open ERP',
            timeoutMs: 130000,
            confirmationMessage: (input, database) =>
                `In ${database}, open ${describeOpenErpRecord(input)}? ` +
                'Nothing is changed; the builder may ask before discarding unsaved work.',
            describe: (input) => `Open ${describeOpenErpRecord(input)}`,
            payload: (input) => {
                const body = { kind: input.kind, number: input.number };
                for (const key of ['customer', 'release_number', 'line_number', 'part_number', 'revision', 'record_ref']) {
                    if (input[key] !== undefined && input[key] !== null) {
                        body[key] = input[key];
                    }
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'get_open_erp_parts_ordered_together',
            route: '/v1/parts/ordered-together',
            capability: 'parts.ordered_together',
            title: 'Find Open ERP parts ordered together',
            invocationMessage: 'Finding parts that customers order together',
            customerScope: 'customer',
            describe: (input) => {
                const options = { years: 3, min_orders: 3, together: 'po', ...input };
                return `parts ordered together (${options.together === 'due_date' ? 'same due date' : 'same PO'}, ` +
                    `at least ${options.min_orders} times in ${options.years} years` +
                    `${input.customer ? `, customer ${input.customer}` : ''})`;
            },
            payload: (input) => {
                const body = {};
                for (const key of ['years', 'min_orders', 'together', 'pairs_only', 'customer', 'part_number', 'limit']) {
                    if (input[key] !== undefined && input[key] !== null) {
                        body[key] = input[key];
                    }
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'show_open_erp_parts_in_crystal_ball',
            route: '/v1/crystal-ball/show-parts',
            capability: 'crystal_ball.show_parts',
            title: 'Show parts in Crystal Ball',
            invocationMessage: 'Showing the parts in Crystal Ball',
            timeoutMs: 130000,
            confirmationMessage: (input, database) => {
                const parts = Array.isArray(input.parts) ? input.parts : [];
                const names = parts.slice(0, 5).map((part) => part.part_number).join(', ');
                return `Switch ${database} to Crystal Ball, showing only ${parts.length} part` +
                    `${parts.length === 1 ? '' : 's'} (${names}${parts.length > 5 ? ', …' : ''})? ` +
                    'Nothing is changed, and Clear Filter restores the previous view.';
            },
            describe: (input) => `Show ${Array.isArray(input.parts) ? input.parts.length : 0} parts in Crystal Ball`,
            payload: (input) => ({
                parts: (input.parts || []).map((part) => ({
                    customer: part.customer,
                    part_number: part.part_number,
                    revision: part.revision || ''
                })),
                ...(input.label ? { label: input.label } : {})
            })
        }),
        registerAgentApiTool(context, {
            name: 'get_open_erp_crystal_ball_numbers',
            route: '/v1/crystal-ball/parts',
            capability: 'crystal_ball.parts',
            title: 'Read Crystal Ball numbers',
            invocationMessage: 'Reading Crystal Ball stock and forecast numbers',
            customerScope: 'parts',
            describe: (input) => {
                const parts = Array.isArray(input.parts) ? input.parts : [];
                const names = parts.slice(0, 5).map((part) => part.part_number).join(', ');
                return `Crystal Ball numbers for ${names}${parts.length > 5 ? ', …' : ''}` +
                    `${input.year ? ` (${input.year})` : ''}`;
            },
            payload: (input) => ({
                parts: (input.parts || []).map((part) => {
                    const body = { part_number: part.part_number };
                    for (const key of ['revision', 'customer']) {
                        if (typeof part[key] === 'string') {
                            body[key] = part[key];
                        }
                    }
                    return body;
                }),
                ...(input.year ? { year: input.year } : {})
            })
        }),
        registerAgentApiTool(context, {
            name: 'propose_open_erp_step_edit',
            route: '/v1/parts/edit-step',
            capability: 'parts.edit_step',
            title: 'Propose a Part Builder step edit',
            invocationMessage:
                "Waiting for you in Open ERP: in the \"Review Assistant's Step Edit\" window, click Save or Cancel",
            // Open ERP waits up to 10 minutes for the person to review the dialog.
            timeoutMs: 610000,
            confirmationMessage: (input, database) => {
                const changes = Object.entries(input.changes || {})
                    .map(([field, value]) => `${field} → ${JSON.stringify(value)}`)
                    .join('; ');
                return `In ${database}, open ${input.part_number} (revision ${input.revision || '(blank)'}, ` +
                    `customer ${input.customer}) and propose changing step ${input.position} ` +
                    `(${input.current_op_type || 'note'}: ${JSON.stringify(input.current_description || '')}): ${changes}? ` +
                    "Open ERP will then show a \"Review Assistant's Step Edit\" window, and this chat waits " +
                    'until you click Save or Cancel there. That Save only puts the change on screen; ' +
                    'click Save in Part Builder afterwards to keep it.';
            },
            describe: (input) => `a proposed edit to step ${input.position} of ${input.part_number}`,
            payload: (input) => ({
                build_ref: input.build_ref,
                part_number: input.part_number,
                revision: input.revision,
                customer: input.customer,
                position: input.position,
                current: { op_type: input.current_op_type, description: input.current_description },
                changes: input.changes
            })
        }),
        registerAgentApiTool(context, {
            name: 'add_open_erp_material_plan_lines',
            route: '/v1/material-plans/add-lines',
            capability: 'material_plans.add_lines',
            title: "Save PO lines to this week's material plan",
            invocationMessage: "Saving the lines to this week's Material Planner plan",
            timeoutMs: 130000,
            confirmationMessage: (input, database) => {
                const lines = (Array.isArray(input.lines) ? input.lines : []).map((line) => {
                    const release = line.release_number ? ` release ${line.release_number}` : '';
                    const number = line.line_number ? ` line ${line.line_number}` : '';
                    return `PO ${line.po_number}${release}${number}: ${line.part_number} rev ${line.revision || '(blank)'}`;
                });
                const material = input.material
                    ? `, with material "${input.material}" on every added line`
                    : ", each with the material last used for that part";
                const notes = input.notes ? ` and add the note "${input.notes}"` : '';
                return `Save these ${lines.length} PO line(s) to "${weeklyPlanName(new Date())}" ` +
                    `(created if needed) in ${database}${material}${notes}? ` +
                    `${lines.join('; ')}. Open ERP saves the plan directly, with max cut and bar length ` +
                    "from Part Builder; lines already in the plan are skipped.";
            },
            describe: (input) => `${(input.lines || []).length} PO line(s) for the material plan`,
            payload: (input) => {
                const body = {
                    lines: (Array.isArray(input.lines) ? input.lines : []).map((line) => {
                        const item = {
                            po_number: line.po_number,
                            part_number: line.part_number,
                            revision: line.revision ?? ''
                        };
                        for (const key of ['release_number', 'line_number']) {
                            if (line[key] !== undefined && line[key] !== null) {
                                item[key] = line[key];
                            }
                        }
                        return item;
                    })
                };
                if (input.material) {
                    body.material = input.material;
                }
                if (input.notes) {
                    body.notes = input.notes;
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'query_open_erp_contacts',
            route: '/v1/contacts/query',
            capability: 'contacts.query',
            title: 'Read Open ERP contacts',
            invocationMessage: 'Looking up contacts in the Contact Registry',
            describe: (input) =>
                `Contact Registry ${input.identities_only ? 'company names and codes' : 'emails and phone numbers'} ` +
                `matching ${JSON.stringify(input.name || '')}`,
            payload: (input) => {
                const body = { name: input.name };
                if (input.kind) {
                    body.kind = input.kind;
                }
                if (input.include_inactive) {
                    body.include_inactive = true;
                }
                if (input.identities_only) {
                    body.identities_only = true;
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'show_open_erp_document',
            route: '/v1/documents/show',
            capability: 'documents.show',
            title: 'Show a saved PDF in File Explorer',
            invocationMessage: 'Finding the saved PDF in Open ERP',
            timeoutMs: 130000,
            confirmationMessage: (input, database) =>
                `Find the saved ${input.kind} ${input.number}` +
                `${input.customer ? ` for ${input.customer}` : ''} in ${database} and select its PDF in File Explorer? ` +
                'Nothing is created or changed.',
            describe: (input) => `the saved ${input.kind} PDF ${input.number}`,
            payload: (input) => {
                const body = { kind: input.kind, number: input.number };
                if (input.customer) {
                    body.customer = input.customer;
                }
                return body;
            }
        }),
        registerAgentApiTool(context, {
            name: 'list_open_erp_documents',
            route: '/v1/documents/list',
            capability: 'documents.list',
            title: "List files in an Open ERP record's folder",
            invocationMessage: "Listing the record's documents in Open ERP",
            timeoutMs: 130000,
            describe: (input) => `the file names, dates and sizes in the document folder of ${describeDocumentFolder(input)}` +
                `${input.subfolder ? `, subfolder ${input.subfolder}` : ''}`,
            payload: (input) => documentFolderPayload(input, 'subfolder')
        }),
        registerAgentApiTool(context, {
            name: 'open_open_erp_document',
            route: '/v1/documents/open',
            capability: 'documents.open',
            title: "Open a file from an Open ERP record's folder",
            invocationMessage: 'Opening the file from Open ERP',
            timeoutMs: 130000,
            confirmationMessage: (input, database) =>
                `In ${database}, open ${input.path} from the document folder of ${describeDocumentFolder(input)} ` +
                "with this computer's default program for that file type? Edgar doesn't see the file's contents.",
            describe: (input) => `Open ${input.path}`,
            payload: (input) => documentFolderPayload(input, 'path')
        }),
        vscode.lm.registerTool('draft_email_in_gmail', {
            prepareInvocation(options) {
                const draft = gmailDraft(options.input || {});
                const lines = [
                    `Open this draft in Gmail${draft.account ? ` (${draft.account})` : ''} in your default web browser? ` +
                    'It is not sent; review it, attach any files and click Send yourself.',
                    '',
                    `To: ${draft.to.join(', ')}`
                ];
                if (draft.cc.length) {
                    lines.push(`Cc: ${draft.cc.join(', ')}`);
                }
                if (draft.bcc.length) {
                    lines.push(`Bcc: ${draft.bcc.join(', ')}`);
                }
                lines.push(`Subject: ${draft.subject || '(none)'}`, '', draft.body);
                const message = new vscode.MarkdownString();
                message.appendText(lines.join('\n'));
                return {
                    invocationMessage: 'Opening the email draft in Gmail',
                    confirmationMessages: { title: 'Open email draft in Gmail', message }
                };
            },
            async invoke(options) {
                const draft = gmailDraft(options.input || {});
                // A string keeps the URL exactly as encoded; a Uri would re-encode the query and could split the body at "&".
                const opened = await vscode.env.openExternal(draft.url);
                return new vscode.LanguageModelToolResult([
                    new vscode.LanguageModelTextPart(JSON.stringify({
                        opened,
                        sent: false,
                        to: draft.to,
                        cc: draft.cc,
                        bcc: draft.bcc,
                        subject: draft.subject,
                        next_step: 'The draft is open in Gmail. The user must review it, attach any files and click Send.'
                    }))
                ]);
            }
        }),
        vscode.lm.registerTool('open_supplier_part_page', {
            prepareInvocation(options) {
                const { supplier, part, url } = supplierPartUrl(options.input || {});
                return {
                    invocationMessage: `Opening ${supplier} part ${part} in your browser`,
                    confirmationMessages: {
                        title: 'Open supplier website',
                        message: `Open ${url} in your default web browser to look up ${supplier} part ${part}?`
                    }
                };
            },
            async invoke(options) {
                const { supplier, part, url } = supplierPartUrl(options.input || {});
                const opened = await vscode.env.openExternal(vscode.Uri.parse(url, true));
                return new vscode.LanguageModelToolResult([
                    new vscode.LanguageModelTextPart(JSON.stringify({ opened, supplier, supplier_part: part, url }))
                ]);
            }
        }),
        vscode.lm.registerTool('get_open_erp_screen_guide', {
            prepareInvocation(options) {
                const module = (options.input || {}).module;
                return { invocationMessage: `Reading the ${screenGuideLabels[module] || 'Open ERP'} screen guide` };
            },
            async invoke(options) {
                const guide = await readScreenGuide(context.extensionPath, (options.input || {}).module);
                return new vscode.LanguageModelToolResult([new vscode.LanguageModelTextPart(guide)]);
            }
        })
    );
}

exports.activate = activate;
