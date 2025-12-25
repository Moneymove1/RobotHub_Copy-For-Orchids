/**
 * Robot Management Page (Admin IDE)
 * Full source code editor, version control, and parameter management
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Button, Select, Space, message, Tree, Modal, Input, Tag, Spin, Empty, List } from 'antd';
import {
    FolderOutlined,
    FileTextOutlined,
    PlusOutlined,
    SaveOutlined,
    HistoryOutlined,
    DownloadOutlined,
    CodeOutlined,
    ScanOutlined,
    CloudUploadOutlined,
    RobotOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Option } = Select;
const { TextArea } = Input;

interface RobotDef {
    id: string;
    name: string;
    version: string;
    language?: string;
    description?: string;
}

interface SourceFile {
    id: string;
    filename: string;
    file_type: string;
    content?: string;
    is_entry_point: boolean;
    updated_at?: string;
}

interface Version {
    id: string;
    version_number: number;
    version_tag?: string;
    changelog?: string;
    created_at: string;
}

const RobotManagementPage: React.FC = () => {
    const [robots, setRobots] = useState<RobotDef[]>([]);
    const [selectedRobot, setSelectedRobot] = useState<RobotDef | null>(null);
    const [files, setFiles] = useState<SourceFile[]>([]);
    const [selectedFile, setSelectedFile] = useState<SourceFile | null>(null);
    const [fileContent, setFileContent] = useState('');
    const [versions, setVersions] = useState<Version[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);

    // Modals
    const [newFileModal, setNewFileModal] = useState(false);
    const [newVersionModal, setNewVersionModal] = useState(false);
    const [versionsModal, setVersionsModal] = useState(false);
    const [newFileName, setNewFileName] = useState('');
    const [newFileType, setNewFileType] = useState('python');
    const [versionTag, setVersionTag] = useState('');
    const [versionChangelog, setVersionChangelog] = useState('');

    // Detected parameters from scanning
    const [detectedParams, setDetectedParams] = useState<any[]>([]);

    useEffect(() => {
        fetchRobots();
    }, []);

    useEffect(() => {
        if (selectedRobot) {
            fetchFiles(selectedRobot.id);
            fetchVersions(selectedRobot.id);
        }
    }, [selectedRobot]);

    const fetchRobots = async () => {
        try {
            const res = await apiService.get('/robots/definitions');
            setRobots(res.data || []);
        } catch (error) {
            // Mock data for development
            setRobots([
                { id: 'robot-1', name: 'GoldScalper Pro', version: '1.2.0', language: 'python', description: 'XAUUSD scalping strategy' },
                { id: 'robot-2', name: 'Forex Master', version: '2.0.1', language: 'mql5', description: 'Multi-pair forex bot' },
            ]);
        }
    };

    const fetchFiles = async (robotId: string) => {
        setIsLoading(true);
        try {
            const res = await apiService.get(`/admin/robots/${robotId}/files`);
            setFiles(res.data?.files || []);
        } catch (error) {
            // Mock data
            setFiles([
                { id: 'file-1', filename: 'strategy.py', file_type: 'python', is_entry_point: true },
                { id: 'file-2', filename: 'indicators.py', file_type: 'python', is_entry_point: false },
                { id: 'file-3', filename: 'config.json', file_type: 'json', is_entry_point: false },
            ]);
        } finally {
            setIsLoading(false);
        }
    };

    const fetchVersions = async (robotId: string) => {
        try {
            const res = await apiService.get(`/admin/robots/${robotId}/versions`);
            setVersions(res.data?.versions || []);
        } catch (error) {
            setVersions([
                { id: 'v-1', version_number: 3, version_tag: 'v1.2.0', changelog: 'Added RSI filter', created_at: new Date().toISOString() },
                { id: 'v-2', version_number: 2, version_tag: 'v1.1.0', changelog: 'Bug fixes', created_at: new Date().toISOString() },
            ]);
        }
    };

    const loadFileContent = async (file: SourceFile) => {
        if (hasUnsavedChanges) {
            Modal.confirm({
                title: 'Unsaved Changes',
                content: 'You have unsaved changes. Discard them?',
                onOk: () => doLoadFile(file),
            });
        } else {
            doLoadFile(file);
        }
    };

    const doLoadFile = async (file: SourceFile) => {
        setSelectedFile(file);
        setIsLoading(true);
        try {
            const res = await apiService.get(`/admin/robots/${selectedRobot?.id}/files/${file.id}`);
            setFileContent(res.data?.content || '');
        } catch (error) {
            // Mock content
            if (file.filename === 'strategy.py') {
                setFileContent(`"""
GoldScalper Pro Strategy
Entry/Exit logic for XAUUSD scalping
"""

class Strategy:
    def __init__(self, risk_per_trade=1.0, max_trades_per_day=5, use_trailing_stop=True):
        self.risk = risk_per_trade
        self.max_trades = max_trades_per_day
        self.trailing = use_trailing_stop
    
    def on_tick(self, bid, ask, time):
        # Main trading logic
        signal = self.analyze_market()
        if signal == "BUY":
            self.open_buy()
        elif signal == "SELL":
            self.open_sell()
    
    def analyze_market(self):
        # Your proprietary logic here
        return None
`);
            } else {
                setFileContent('// File content goes here...');
            }
        } finally {
            setIsLoading(false);
            setHasUnsavedChanges(false);
        }
    };

    const handleSaveFile = async () => {
        if (!selectedFile || !selectedRobot) return;

        setIsSaving(true);
        try {
            await apiService.put(`/admin/robots/${selectedRobot.id}/files/${selectedFile.id}`, {
                content: fileContent
            });
            message.success('File saved');
            setHasUnsavedChanges(false);
        } catch (error) {
            message.error('Failed to save');
        } finally {
            setIsSaving(false);
        }
    };

    const handleCreateFile = async () => {
        if (!selectedRobot || !newFileName) return;

        try {
            await apiService.post(`/admin/robots/${selectedRobot.id}/files`, {
                filename: newFileName,
                file_type: newFileType,
                content: `# ${newFileName}\n# Created ${new Date().toISOString()}\n`,
                is_entry_point: false
            });
            message.success('File created');
            setNewFileModal(false);
            setNewFileName('');
            fetchFiles(selectedRobot.id);
        } catch (error) {
            message.error('Failed to create file');
        }
    };

    const handleCreateVersion = async () => {
        if (!selectedRobot) return;

        try {
            const res = await apiService.post(`/admin/robots/${selectedRobot.id}/versions`, {
                version_tag: versionTag,
                changelog: versionChangelog
            });
            message.success(`Version ${res.data?.version_number} created`);
            setNewVersionModal(false);
            setVersionTag('');
            setVersionChangelog('');
            fetchVersions(selectedRobot.id);
        } catch (error) {
            message.error('Failed to create version');
        }
    };

    const handleScanParameters = async () => {
        if (!selectedRobot) return;

        try {
            const res = await apiService.post(`/admin/robots/${selectedRobot.id}/scan-parameters`);
            setDetectedParams(res.data?.detected_parameters || []);
            message.success(`Found ${res.data?.detected_parameters?.length || 0} parameters`);
        } catch (error) {
            message.error('Failed to scan parameters');
        }
    };

    const fileTree = files.map(f => ({
        key: f.id,
        title: (
            <span className="flex items-center gap-2">
                {f.is_entry_point && <Tag color="green" className="!text-xs">main</Tag>}
                {f.filename}
            </span>
        ),
        icon: <FileTextOutlined className={f.file_type === 'python' ? 'text-yellow-400' : f.file_type === 'json' ? 'text-orange-400' : 'text-blue-400'} />,
        isLeaf: true,
        file: f,
    }));

    return (
        <div className="p-6">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                        <CodeOutlined className="text-emerald-400" />
                        Robot Source Code Management
                    </h1>
                    <p className="text-slate-400 mt-1">Edit, version, and deploy your trading robot source code</p>
                </div>
                <Space>
                    <Button icon={<ScanOutlined />} onClick={handleScanParameters}>
                        Scan Parameters
                    </Button>
                    <Button icon={<HistoryOutlined />} onClick={() => setVersionsModal(true)}>
                        Versions
                    </Button>
                    <Button type="primary" icon={<CloudUploadOutlined />} className="!bg-emerald-500">
                        Deploy to Sandbox
                    </Button>
                </Space>
            </div>

            <Row gutter={16}>
                {/* Left: Robot & File Tree */}
                <Col span={6}>
                    <Card className="!bg-slate-800 !border-slate-700 mb-4" size="small">
                        <Select
                            placeholder="Select Robot"
                            className="w-full"
                            value={selectedRobot?.id}
                            onChange={(id) => setSelectedRobot(robots.find(r => r.id === id) || null)}
                        >
                            {robots.map(r => (
                                <Option key={r.id} value={r.id}>
                                    <span className="flex items-center gap-2">
                                        <RobotOutlined />
                                        {r.name} <Tag className="ml-2">{r.version}</Tag>
                                    </span>
                                </Option>
                            ))}
                        </Select>
                    </Card>

                    <Card
                        className="!bg-slate-800 !border-slate-700"
                        title={
                            <span className="text-white flex items-center justify-between">
                                <span><FolderOutlined className="mr-2" />Files</span>
                                <Button type="text" size="small" icon={<PlusOutlined />} onClick={() => setNewFileModal(true)} />
                            </span>
                        }
                        size="small"
                    >
                        {isLoading ? (
                            <div className="text-center py-4"><Spin /></div>
                        ) : files.length === 0 ? (
                            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No files" />
                        ) : (
                            <Tree
                                showIcon
                                treeData={fileTree}
                                selectedKeys={selectedFile ? [selectedFile.id] : []}
                                onSelect={(_, { node }) => {
                                    const file = (node as any).file;
                                    if (file) loadFileContent(file);
                                }}
                                className="!bg-transparent"
                            />
                        )}
                    </Card>

                    {/* Detected Parameters */}
                    {detectedParams.length > 0 && (
                        <Card className="!bg-slate-800 !border-slate-700 mt-4" title={<span className="text-white">Detected Parameters</span>} size="small">
                            <List
                                size="small"
                                dataSource={detectedParams}
                                renderItem={(param: any) => (
                                    <List.Item className="!border-slate-700 !py-1">
                                        <div className="text-slate-300 text-xs">
                                            <strong>{param.name}</strong>: {param.type} = {param.default}
                                        </div>
                                    </List.Item>
                                )}
                            />
                        </Card>
                    )}
                </Col>

                {/* Center: Code Editor */}
                <Col span={18}>
                    <Card
                        className="!bg-slate-800 !border-slate-700"
                        title={
                            <div className="flex items-center justify-between">
                                <span className="text-white">
                                    {selectedFile ? (
                                        <>
                                            <FileTextOutlined className="mr-2" />
                                            {selectedFile.filename}
                                            {hasUnsavedChanges && <Tag color="warning" className="ml-2">Unsaved</Tag>}
                                        </>
                                    ) : (
                                        'Select a file to edit'
                                    )}
                                </span>
                                {selectedFile && (
                                    <Space>
                                        <Button
                                            icon={<SaveOutlined />}
                                            onClick={handleSaveFile}
                                            loading={isSaving}
                                            disabled={!hasUnsavedChanges}
                                        >
                                            Save
                                        </Button>
                                        <Button
                                            type="primary"
                                            icon={<SaveOutlined />}
                                            onClick={() => setNewVersionModal(true)}
                                            className="!bg-emerald-500"
                                        >
                                            Save as New Version
                                        </Button>
                                    </Space>
                                )}
                            </div>
                        }
                    >
                        {selectedFile ? (
                            <TextArea
                                value={fileContent}
                                onChange={(e) => {
                                    setFileContent(e.target.value);
                                    setHasUnsavedChanges(true);
                                }}
                                className="!bg-slate-900 !text-slate-100 font-mono !border-slate-700"
                                style={{ minHeight: 500 }}
                                placeholder="// Your code here..."
                            />
                        ) : (
                            <div className="h-[500px] flex items-center justify-center">
                                <Empty
                                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                                    description={<span className="text-slate-400">Select a robot and file to start editing</span>}
                                />
                            </div>
                        )}
                    </Card>
                </Col>
            </Row>

            {/* New File Modal */}
            <Modal
                title="Create New File"
                open={newFileModal}
                onCancel={() => setNewFileModal(false)}
                onOk={handleCreateFile}
            >
                <Space direction="vertical" className="w-full">
                    <Input
                        placeholder="Filename (e.g., indicators.py)"
                        value={newFileName}
                        onChange={(e) => setNewFileName(e.target.value)}
                    />
                    <Select value={newFileType} onChange={setNewFileType} className="w-full">
                        <Option value="python">Python (.py)</Option>
                        <Option value="mql5">MQL5 (.mq5)</Option>
                        <Option value="json">JSON (.json)</Option>
                    </Select>
                </Space>
            </Modal>

            {/* New Version Modal */}
            <Modal
                title="Create New Version"
                open={newVersionModal}
                onCancel={() => setNewVersionModal(false)}
                onOk={handleCreateVersion}
            >
                <Space direction="vertical" className="w-full">
                    <Input
                        placeholder="Version Tag (e.g., v1.3.0)"
                        value={versionTag}
                        onChange={(e) => setVersionTag(e.target.value)}
                    />
                    <TextArea
                        placeholder="Changelog (what changed in this version?)"
                        value={versionChangelog}
                        onChange={(e) => setVersionChangelog(e.target.value)}
                        rows={4}
                    />
                </Space>
            </Modal>

            {/* Versions History Modal */}
            <Modal
                title="Version History"
                open={versionsModal}
                onCancel={() => setVersionsModal(false)}
                footer={null}
                width={600}
            >
                <List
                    dataSource={versions}
                    renderItem={(v) => (
                        <List.Item
                            actions={[
                                <Button type="link" key="restore">Restore</Button>,
                                <Button type="link" key="download" icon={<DownloadOutlined />}>Download</Button>,
                            ]}
                        >
                            <List.Item.Meta
                                title={<span className="text-white">Version {v.version_number} {v.version_tag && <Tag>{v.version_tag}</Tag>}</span>}
                                description={
                                    <div className="text-slate-400">
                                        <div>{v.changelog || 'No changelog'}</div>
                                        <div className="text-xs">{new Date(v.created_at).toLocaleString()}</div>
                                    </div>
                                }
                            />
                        </List.Item>
                    )}
                />
            </Modal>
        </div>
    );
};

export default RobotManagementPage;
