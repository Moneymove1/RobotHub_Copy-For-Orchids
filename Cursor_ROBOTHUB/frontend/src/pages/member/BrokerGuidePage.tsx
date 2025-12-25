/**
 * BrokerGuidePage - Recommended Brokers Guide
 * Helps users choose and connect to supported brokers
 * Modern, clean design with step-by-step instructions
 */
import React, { useState } from 'react';
import {
    Card,
    Button,
    Tag,
    Rate,
    Tabs,
    Steps,
    Typography,
    Space,
    Badge,
    Tooltip,
    Collapse,
    Modal,
    Alert,
    Divider
} from 'antd';
import {
    BankOutlined,
    CheckCircleOutlined,
    StarOutlined,
    RocketOutlined,
    SafetyOutlined,
    GlobalOutlined,
    DollarOutlined,
    ThunderboltOutlined,
    CustomerServiceOutlined,
    ArrowRightOutlined,
    InfoCircleOutlined,
    CopyOutlined,
    ExternalLinkOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;
const { TabPane } = Tabs;
const { Panel } = Collapse;

// Broker data
interface Broker {
    id: string;
    name: string;
    logo: string;
    description: string;
    rating: number;
    minDeposit: number;
    maxLeverage: string;
    spreads: string;
    platforms: ('MT4' | 'MT5')[];
    features: string[];
    pros: string[];
    cons: string[];
    regulators: string[];
    depositMethods: string[];
    signupUrl: string;
    serversMT4: string[];
    serversMT5: string[];
    recommended: boolean;
    accountTypes: string[];
}

const BROKERS: Broker[] = [
    {
        id: 'puprime',
        name: 'PuPrime',
        logo: '🏦',
        description: 'Premier multi-asset broker with ultra-low spreads and premium trading conditions. Our recommended partner for Gold trading.',
        rating: 4.8,
        minDeposit: 50,
        maxLeverage: '1:500',
        spreads: 'From 0.0 pips',
        platforms: ['MT4', 'MT5'],
        features: ['Ultra Low Spreads', 'Fast Execution', '24/7 Support', 'Copy Trading', 'VPS Available'],
        pros: ['Excellent for Gold trading', 'Multiple account types', 'Strong regulation', 'Low minimum deposit'],
        cons: ['Limited crypto pairs', 'No US clients'],
        regulators: ['ASIC', 'FSA'],
        depositMethods: ['Bank Wire', 'Credit Card', 'Crypto', 'Skrill', 'Neteller'],
        signupUrl: 'https://www.puprime.com/',
        serversMT4: ['PUPrime-Live', 'PUPrime-Demo'],
        serversMT5: ['PUPrime-MT5-Live', 'PUPrime-MT5-Demo'],
        recommended: true,
        accountTypes: ['Standard', 'Prime', 'ECN', 'Islamic']
    },
    {
        id: 'icmarkets',
        name: 'IC Markets',
        logo: '🌐',
        description: 'Australian-based broker known for its raw spreads and fast execution. Popular among professional traders and algo-trading.',
        rating: 4.7,
        minDeposit: 200,
        maxLeverage: '1:500',
        spreads: 'From 0.0 pips',
        platforms: ['MT4', 'MT5'],
        features: ['Raw Spreads', 'Low Latency', 'cTrader Available', 'Algo Trading', 'MAM/PAMM'],
        pros: ['Ultra-low latency', 'Great for scalping', 'Multiple platforms', 'Transparent pricing'],
        cons: ['Higher minimum deposit', 'Limited educational content'],
        regulators: ['ASIC', 'CySEC', 'FSA'],
        depositMethods: ['Bank Wire', 'Credit Card', 'PayPal', 'Skrill', 'Crypto'],
        signupUrl: 'https://www.icmarkets.com/',
        serversMT4: ['ICMarketsSC-Live', 'ICMarketsSC-Demo'],
        serversMT5: ['ICMarketsSC-MT5-Live', 'ICMarketsSC-MT5-Demo'],
        recommended: true,
        accountTypes: ['Standard', 'Raw Spread', 'cTrader']
    },
    {
        id: 'pepperstone',
        name: 'Pepperstone',
        logo: '🌶️',
        description: 'Award-winning broker with competitive spreads and excellent customer service. Great for both beginners and advanced traders.',
        rating: 4.6,
        minDeposit: 200,
        maxLeverage: '1:500',
        spreads: 'From 0.0 pips',
        platforms: ['MT4', 'MT5'],
        features: ['Razor Accounts', 'Social Trading', 'Smart Trader Tools', 'TradingView Integration'],
        pros: ['Excellent support', 'Wide range of instruments', 'Good educational resources', 'No dealing desk'],
        cons: ['No fixed spreads', 'Limited research tools'],
        regulators: ['ASIC', 'FCA', 'CySEC', 'BaFin'],
        depositMethods: ['Bank Wire', 'Credit Card', 'PayPal', 'Skrill', 'POLi'],
        signupUrl: 'https://www.pepperstone.com/',
        serversMT4: ['Pepperstone-Live', 'Pepperstone-Demo'],
        serversMT5: ['Pepperstone-MT5-Live', 'Pepperstone-MT5-Demo'],
        recommended: false,
        accountTypes: ['Standard', 'Razor']
    },
    {
        id: 'xm',
        name: 'XM',
        logo: '✖️',
        description: 'Global broker with millions of clients worldwide. Known for generous bonuses and excellent educational content.',
        rating: 4.5,
        minDeposit: 5,
        maxLeverage: '1:888',
        spreads: 'From 0.6 pips',
        platforms: ['MT4', 'MT5'],
        features: ['Low Minimum Deposit', 'Free VPS', 'Loyalty Program', 'Webinars'],
        pros: ['Very low minimum deposit', 'Extensive education', 'Multiple account types', 'Free VPS'],
        cons: ['Wider spreads on some pairs', 'Limited payment methods in some regions'],
        regulators: ['ASIC', 'CySEC', 'FCA', 'DFSA'],
        depositMethods: ['Bank Wire', 'Credit Card', 'Skrill', 'Neteller'],
        signupUrl: 'https://www.xm.com/',
        serversMT4: ['XMGlobal-MT4'],
        serversMT5: ['XMGlobal-MT5'],
        recommended: false,
        accountTypes: ['Micro', 'Standard', 'XM Ultra Low', 'Shares']
    },
    {
        id: 'oanda',
        name: 'OANDA',
        logo: '🔵',
        description: 'Established US broker with strong regulation and advanced trading tools. Great for forex and CFD trading.',
        rating: 4.4,
        minDeposit: 0,
        maxLeverage: '1:50',
        spreads: 'From 0.8 pips',
        platforms: ['MT4'],
        features: ['No Minimum Deposit', 'Advanced Analytics', 'API Trading', 'Regulatory Trust'],
        pros: ['No minimum deposit', 'Strong regulation', 'Good for US traders', 'Advanced tools'],
        cons: ['Lower leverage', 'MT5 not available', 'Higher spreads'],
        regulators: ['NFA', 'CFTC', 'FCA', 'ASIC'],
        depositMethods: ['Bank Wire', 'Credit Card', 'PayPal'],
        signupUrl: 'https://www.oanda.com/',
        serversMT4: ['OANDA-v20-Live-1', 'OANDA-Demo-1'],
        serversMT5: [],
        recommended: false,
        accountTypes: ['Standard', 'Core']
    }
];

// Setup steps for connecting broker
const SETUP_STEPS = [
    {
        title: 'Create Account',
        description: 'Sign up with your chosen broker and complete verification',
        details: [
            'Visit broker website and click "Open Account"',
            'Fill in your personal information',
            'Verify your email address',
            'Complete identity verification (KYC)',
            'Wait for account approval (usually 1-24 hours)'
        ]
    },
    {
        title: 'Fund Your Account',
        description: 'Deposit funds using your preferred payment method',
        details: [
            'Log into your broker portal',
            'Navigate to "Deposit Funds"',
            'Choose your payment method',
            'Enter deposit amount (minimum varies by broker)',
            'Complete the transaction'
        ]
    },
    {
        title: 'Get MT4/MT5 Credentials',
        description: 'Obtain your trading account login details',
        details: [
            'Check your email for "Account Details"',
            'Note your Login ID (account number)',
            'Save your Trading Password',
            'Record the Server Name (e.g., PUPrime-Live)',
            'Keep these credentials secure'
        ]
    },
    {
        title: 'Connect to RobotHub',
        description: 'Link your trading account to our platform',
        details: [
            'Go to "MT5 Accounts" in RobotHub',
            'Click "Link Account"',
            'Select your platform (MT4 or MT5)',
            'Choose your broker/server',
            'Enter your Login ID and Password',
            'Click "Test Connection" to verify'
        ]
    }
];

const BrokerGuidePage: React.FC = () => {
    const navigate = useNavigate();
    const [selectedBroker, setSelectedBroker] = useState<Broker | null>(null);
    const [detailModalOpen, setDetailModalOpen] = useState(false);
    const [currentTab, setCurrentTab] = useState('recommended');

    const copyToClipboard = (text: string) => {
        navigator.clipboard.writeText(text);
        // Could add a success message here
    };

    const BrokerCard: React.FC<{ broker: Broker }> = ({ broker }) => (
        <Card
            className={`bg-slate-800/40 border-slate-700/50 hover:border-slate-600 transition-all cursor-pointer relative overflow-hidden ${
                broker.recommended ? 'ring-2 ring-emerald-500/30' : ''
            }`}
            onClick={() => {
                setSelectedBroker(broker);
                setDetailModalOpen(true);
            }}
        >
            {broker.recommended && (
                <div className="absolute top-0 right-0">
                    <Badge.Ribbon text="Recommended" color="green" />
                </div>
            )}
            
            <div className="flex items-start gap-4">
                <div className="w-16 h-16 bg-slate-700/50 rounded-xl flex items-center justify-center text-3xl">
                    {broker.logo}
                </div>
                <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                        <Text className="text-lg font-semibold text-white">{broker.name}</Text>
                        <Rate disabled defaultValue={broker.rating} allowHalf className="text-sm text-amber-400" />
                    </div>
                    <Paragraph className="text-slate-400 text-sm mb-3 line-clamp-2">
                        {broker.description}
                    </Paragraph>
                    
                    <div className="flex flex-wrap gap-2 mb-3">
                        {broker.platforms.map(platform => (
                            <Tag 
                                key={platform} 
                                color={platform === 'MT5' ? 'green' : 'blue'}
                                className="m-0"
                            >
                                {platform}
                            </Tag>
                        ))}
                        {broker.features.slice(0, 2).map(feature => (
                            <Tag key={feature} className="m-0 bg-slate-700 border-0 text-slate-300">
                                {feature}
                            </Tag>
                        ))}
                    </div>
                    
                    <div className="flex items-center justify-between">
                        <div className="flex gap-4 text-xs text-slate-500">
                            <span><DollarOutlined /> Min ${broker.minDeposit}</span>
                            <span><ThunderboltOutlined /> {broker.maxLeverage}</span>
                        </div>
                        <Button 
                            type="link" 
                            size="small"
                            className="text-emerald-400 p-0"
                            onClick={(e) => {
                                e.stopPropagation();
                                setSelectedBroker(broker);
                                setDetailModalOpen(true);
                            }}
                        >
                            View Details <ArrowRightOutlined />
                        </Button>
                    </div>
                </div>
            </div>
        </Card>
    );

    return (
        <div className="broker-guide-page max-w-7xl mx-auto px-4 py-8">
            {/* Header */}
            <div className="mb-8">
                <div className="flex items-center gap-3 mb-2">
                    <div className="h-12 w-12 bg-emerald-500/10 rounded-xl flex items-center justify-center border border-emerald-500/20">
                        <BankOutlined className="text-2xl text-emerald-500" />
                    </div>
                    <div>
                        <Title level={2} className="!text-white !mb-0">
                            Broker Connection Guide
                        </Title>
                        <Text className="text-slate-400">
                            Choose a broker and connect your trading account
                        </Text>
                    </div>
                </div>
            </div>

            {/* Alert */}
            <Alert
                message="Important: Choose Your Broker Carefully"
                description="We recommend brokers based on reliability, spreads, and compatibility with our trading robots. PuPrime is our preferred partner for Gold trading strategies."
                type="info"
                showIcon
                icon={<InfoCircleOutlined />}
                className="mb-8 !bg-blue-500/10 !border-blue-500/20"
            />

            {/* Main Content */}
            <Tabs 
                activeKey={currentTab} 
                onChange={setCurrentTab}
                className="broker-tabs"
            >
                <TabPane 
                    tab={<span><StarOutlined /> Recommended Brokers</span>} 
                    key="recommended"
                >
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                        {BROKERS.filter(b => b.recommended).map(broker => (
                            <BrokerCard key={broker.id} broker={broker} />
                        ))}
                    </div>
                    
                    <Title level={4} className="!text-white mb-4">
                        Other Supported Brokers
                    </Title>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {BROKERS.filter(b => !b.recommended).map(broker => (
                            <BrokerCard key={broker.id} broker={broker} />
                        ))}
                    </div>
                </TabPane>

                <TabPane 
                    tab={<span><RocketOutlined /> Setup Guide</span>} 
                    key="setup"
                >
                    <Card className="bg-slate-800/40 border-slate-700/50 mb-8">
                        <Title level={4} className="!text-white mb-6">
                            How to Connect Your Trading Account
                        </Title>
                        
                        <Steps 
                            direction="vertical" 
                            current={-1}
                            className="setup-steps"
                        >
                            {SETUP_STEPS.map((step, index) => (
                                <Steps.Step
                                    key={index}
                                    title={<span className="text-white font-medium">{step.title}</span>}
                                    description={
                                        <div className="mt-2">
                                            <Text className="text-slate-400 block mb-3">{step.description}</Text>
                                            <Collapse ghost>
                                                <Panel 
                                                    header={<span className="text-emerald-400">View detailed steps</span>} 
                                                    key="1"
                                                >
                                                    <ul className="space-y-2 text-slate-300">
                                                        {step.details.map((detail, i) => (
                                                            <li key={i} className="flex items-start gap-2">
                                                                <CheckCircleOutlined className="text-emerald-500 mt-1" />
                                                                <span>{detail}</span>
                                                            </li>
                                                        ))}
                                                    </ul>
                                                </Panel>
                                            </Collapse>
                                        </div>
                                    }
                                    icon={<span className="text-emerald-500">{index + 1}</span>}
                                />
                            ))}
                        </Steps>
                        
                        <Divider className="!border-slate-700" />
                        
                        <div className="text-center">
                            <Button
                                type="primary"
                                size="large"
                                onClick={() => navigate('/mt5-accounts')}
                                className="bg-emerald-500 hover:bg-emerald-600 border-0 h-12 px-8"
                            >
                                Connect Your Account Now <ArrowRightOutlined />
                            </Button>
                        </div>
                    </Card>
                </TabPane>

                <TabPane 
                    tab={<span><SafetyOutlined /> Security</span>} 
                    key="security"
                >
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <Card className="bg-slate-800/40 border-slate-700/50">
                            <div className="flex items-start gap-4">
                                <div className="w-12 h-12 bg-green-500/10 rounded-lg flex items-center justify-center">
                                    <SafetyOutlined className="text-2xl text-green-500" />
                                </div>
                                <div>
                                    <Title level={5} className="!text-white !mb-2">
                                        AES-256 Encryption
                                    </Title>
                                    <Paragraph className="text-slate-400 !mb-0">
                                        Your trading credentials are encrypted using military-grade AES-256-GCM 
                                        encryption before being stored securely in our database.
                                    </Paragraph>
                                </div>
                            </div>
                        </Card>
                        
                        <Card className="bg-slate-800/40 border-slate-700/50">
                            <div className="flex items-start gap-4">
                                <div className="w-12 h-12 bg-blue-500/10 rounded-lg flex items-center justify-center">
                                    <GlobalOutlined className="text-2xl text-blue-500" />
                                </div>
                                <div>
                                    <Title level={5} className="!text-white !mb-2">
                                        Secure Connection
                                    </Title>
                                    <Paragraph className="text-slate-400 !mb-0">
                                        All connections to your broker are made through secure, 
                                        SSL-encrypted channels. We never store your password in plain text.
                                    </Paragraph>
                                </div>
                            </div>
                        </Card>
                        
                        <Card className="bg-slate-800/40 border-slate-700/50">
                            <div className="flex items-start gap-4">
                                <div className="w-12 h-12 bg-purple-500/10 rounded-lg flex items-center justify-center">
                                    <CustomerServiceOutlined className="text-2xl text-purple-500" />
                                </div>
                                <div>
                                    <Title level={5} className="!text-white !mb-2">
                                        Broker Verification
                                    </Title>
                                    <Paragraph className="text-slate-400 !mb-0">
                                        We only support regulated brokers with proper licensing. 
                                        Each broker undergoes our verification process.
                                    </Paragraph>
                                </div>
                            </div>
                        </Card>
                        
                        <Card className="bg-slate-800/40 border-slate-700/50">
                            <div className="flex items-start gap-4">
                                <div className="w-12 h-12 bg-amber-500/10 rounded-lg flex items-center justify-center">
                                    <ThunderboltOutlined className="text-2xl text-amber-500" />
                                </div>
                                <div>
                                    <Title level={5} className="!text-white !mb-2">
                                        Isolated Execution
                                    </Title>
                                    <Paragraph className="text-slate-400 !mb-0">
                                        Your robot runs in an isolated cloud environment. 
                                        Manual trades and robot trades are separated by Magic Number.
                                    </Paragraph>
                                </div>
                            </div>
                        </Card>
                    </div>
                </TabPane>

                <TabPane 
                    tab={<span><CustomerServiceOutlined /> FAQ</span>} 
                    key="faq"
                >
                    <Card className="bg-slate-800/40 border-slate-700/50">
                        <Collapse ghost>
                            <Panel 
                                header={<span className="text-white">What credentials do I need to connect?</span>}
                                key="1"
                            >
                                <Paragraph className="text-slate-400">
                                    You need your MT4/MT5 Login ID (account number), Trading Password 
                                    (not investor password), and Server Name. These are provided by your 
                                    broker when you open an account.
                                </Paragraph>
                            </Panel>
                            
                            <Panel 
                                header={<span className="text-white">Can I use my existing broker account?</span>}
                                key="2"
                            >
                                <Paragraph className="text-slate-400">
                                    Yes! If you already have an MT4 or MT5 account with a supported broker, 
                                    you can connect it directly. No need to open a new account.
                                </Paragraph>
                            </Panel>
                            
                            <Panel 
                                header={<span className="text-white">Is my trading password safe?</span>}
                                key="3"
                            >
                                <Paragraph className="text-slate-400">
                                    Absolutely. Your password is encrypted using AES-256-GCM encryption 
                                    before storage. Our system only decrypts it when connecting to your 
                                    broker, and it's never stored in plain text.
                                </Paragraph>
                            </Panel>
                            
                            <Panel 
                                header={<span className="text-white">Can I use demo accounts?</span>}
                                key="4"
                            >
                                <Paragraph className="text-slate-400">
                                    Yes! We recommend testing with a demo account first. Simply select 
                                    your broker's demo server when connecting (e.g., PUPrime-Demo).
                                </Paragraph>
                            </Panel>
                            
                            <Panel 
                                header={<span className="text-white">What if my broker isn't listed?</span>}
                                key="5"
                            >
                                <Paragraph className="text-slate-400">
                                    Contact our support team. We can add support for additional brokers 
                                    if they offer MT4/MT5 and meet our security requirements.
                                </Paragraph>
                            </Panel>
                            
                            <Panel 
                                header={<span className="text-white">Can I connect multiple accounts?</span>}
                                key="6"
                            >
                                <Paragraph className="text-slate-400">
                                    Yes, you can connect multiple trading accounts from different brokers. 
                                    Each account can have its own robot configuration.
                                </Paragraph>
                            </Panel>
                        </Collapse>
                    </Card>
                </TabPane>
            </Tabs>

            {/* Broker Detail Modal */}
            <Modal
                title={null}
                open={detailModalOpen}
                onCancel={() => setDetailModalOpen(false)}
                footer={null}
                width={700}
                className="broker-detail-modal"
            >
                {selectedBroker && (
                    <div>
                        {/* Header */}
                        <div className="flex items-center gap-4 mb-6">
                            <div className="w-20 h-20 bg-slate-700/50 rounded-xl flex items-center justify-center text-4xl">
                                {selectedBroker.logo}
                            </div>
                            <div className="flex-1">
                                <div className="flex items-center gap-3 mb-1">
                                    <Title level={3} className="!text-white !mb-0">
                                        {selectedBroker.name}
                                    </Title>
                                    {selectedBroker.recommended && (
                                        <Tag color="green">Recommended</Tag>
                                    )}
                                </div>
                                <Rate disabled defaultValue={selectedBroker.rating} allowHalf className="text-amber-400" />
                            </div>
                        </div>

                        <Paragraph className="text-slate-400 mb-6">
                            {selectedBroker.description}
                        </Paragraph>

                        {/* Key Info */}
                        <div className="grid grid-cols-4 gap-4 mb-6">
                            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
                                <Text className="text-slate-500 text-xs block">Min Deposit</Text>
                                <Text className="text-white font-semibold">${selectedBroker.minDeposit}</Text>
                            </div>
                            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
                                <Text className="text-slate-500 text-xs block">Max Leverage</Text>
                                <Text className="text-white font-semibold">{selectedBroker.maxLeverage}</Text>
                            </div>
                            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
                                <Text className="text-slate-500 text-xs block">Spreads</Text>
                                <Text className="text-white font-semibold">{selectedBroker.spreads}</Text>
                            </div>
                            <div className="bg-slate-800/50 rounded-lg p-3 text-center">
                                <Text className="text-slate-500 text-xs block">Platforms</Text>
                                <Text className="text-white font-semibold">{selectedBroker.platforms.join(', ')}</Text>
                            </div>
                        </div>

                        {/* Features */}
                        <div className="mb-6">
                            <Title level={5} className="!text-white !mb-3">Features</Title>
                            <div className="flex flex-wrap gap-2">
                                {selectedBroker.features.map(feature => (
                                    <Tag key={feature} className="bg-emerald-500/10 border-emerald-500/20 text-emerald-400">
                                        <CheckCircleOutlined className="mr-1" />
                                        {feature}
                                    </Tag>
                                ))}
                            </div>
                        </div>

                        {/* Servers */}
                        <div className="mb-6">
                            <Title level={5} className="!text-white !mb-3">Server Names (Copy for Connection)</Title>
                            <div className="grid grid-cols-2 gap-4">
                                {selectedBroker.serversMT4.length > 0 && (
                                    <div>
                                        <Text className="text-slate-500 text-sm block mb-2">MT4 Servers</Text>
                                        {selectedBroker.serversMT4.map(server => (
                                            <div 
                                                key={server}
                                                className="flex items-center justify-between bg-slate-800/50 rounded p-2 mb-2"
                                            >
                                                <code className="text-blue-400">{server}</code>
                                                <Tooltip title="Copy">
                                                    <Button 
                                                        type="text" 
                                                        size="small" 
                                                        icon={<CopyOutlined />}
                                                        onClick={() => copyToClipboard(server)}
                                                        className="text-slate-400"
                                                    />
                                                </Tooltip>
                                            </div>
                                        ))}
                                    </div>
                                )}
                                {selectedBroker.serversMT5.length > 0 && (
                                    <div>
                                        <Text className="text-slate-500 text-sm block mb-2">MT5 Servers</Text>
                                        {selectedBroker.serversMT5.map(server => (
                                            <div 
                                                key={server}
                                                className="flex items-center justify-between bg-slate-800/50 rounded p-2 mb-2"
                                            >
                                                <code className="text-emerald-400">{server}</code>
                                                <Tooltip title="Copy">
                                                    <Button 
                                                        type="text" 
                                                        size="small" 
                                                        icon={<CopyOutlined />}
                                                        onClick={() => copyToClipboard(server)}
                                                        className="text-slate-400"
                                                    />
                                                </Tooltip>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Regulators */}
                        <div className="mb-6">
                            <Title level={5} className="!text-white !mb-3">Regulation</Title>
                            <div className="flex flex-wrap gap-2">
                                {selectedBroker.regulators.map(reg => (
                                    <Tag key={reg} className="bg-slate-700 border-0 text-slate-300">
                                        <SafetyOutlined className="mr-1" />
                                        {reg}
                                    </Tag>
                                ))}
                            </div>
                        </div>

                        {/* Actions */}
                        <Divider className="!border-slate-700" />
                        <div className="flex gap-4">
                            <Button
                                type="primary"
                                size="large"
                                onClick={() => navigate('/mt5-accounts')}
                                className="flex-1 bg-emerald-500 hover:bg-emerald-600 border-0"
                            >
                                Connect Account <ArrowRightOutlined />
                            </Button>
                            <Button
                                size="large"
                                onClick={() => window.open(selectedBroker.signupUrl, '_blank')}
                                className="flex-1 border-slate-600 text-white hover:border-slate-500"
                            >
                                Open Broker Account <ExternalLinkOutlined />
                            </Button>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    );
};

export default BrokerGuidePage;
