/**
 * Community Page
 * Premium Social features and discussions
 */
import React, { useState, useEffect } from 'react';
import { Card, Typography, Button, Input, Avatar, List, Tag, Space, Modal, message, Tabs, Divider, Tooltip } from 'antd';
import {
  TeamOutlined,
  UserOutlined,
  LikeOutlined,
  LikeFilled,
  CommentOutlined,
  PlusOutlined,
  SendOutlined,
  FireOutlined,
  StarOutlined,
  GlobalOutlined
} from '@ant-design/icons';
import { apiService } from '../../services/api';
import { useAuth } from '../../hooks/useAuth';
import { useCapabilities } from '../../hooks/useCapabilities';
import LockedCard from '../../components/common/LockedCard';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

interface Post {
  id: string;
  authorId: string;
  authorName: string;
  authorAvatar?: string;
  content: string;
  likes: number;
  comments: number;
  isLiked: boolean;
  createdAt: string;
  group?: string;
}

interface Comment {
  id: string;
  authorName: string;
  content: string;
  createdAt: string;
}

const CommunityPage: React.FC = () => {
  const { user } = useAuth();
  const { hasCapability } = useCapabilities();
  const [posts, setPosts] = useState<Post[]>([]);
  const [selectedPost, setSelectedPost] = useState<Post | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [, setIsLoading] = useState(true);
  const [isNewPostModalOpen, setIsNewPostModalOpen] = useState(false);
  const [isCommentsModalOpen, setIsCommentsModalOpen] = useState(false);
  const [newPostContent, setNewPostContent] = useState('');
  const [newComment, setNewComment] = useState('');

  useEffect(() => {
    if (hasCapability('community') || hasCapability('vip')) {
      fetchPosts();
    } else {
      setIsLoading(false);
    }
  }, [hasCapability]);

  const fetchPosts = async () => {
    try {
      setIsLoading(true);
      const response = await apiService.get('/community/posts?limit=20');
      setPosts(response.data);
    } catch (error) {
      console.error('Failed to fetch posts:', error);
      // Mock data
      setPosts([
        { id: '1', authorId: '1', authorName: 'John Trader', content: 'Just made my best trade of the month! EUR/USD long position hit all TPs 🎯 +120 pips secured.', likes: 24, comments: 8, isLiked: false, createdAt: new Date().toISOString(), group: 'general' },
        { id: '2', authorId: '2', authorName: 'Jane Pro', content: 'Remember: patience is key in trading. Don\'t chase the market, let it come to you. The new signal algorithm is detecting strong divergence on GOLD.', likes: 45, comments: 12, isLiked: true, createdAt: new Date(Date.now() - 3600000).toISOString(), group: 'tips' },
        { id: '3', authorId: '3', authorName: 'Mike Robot', content: 'The robot has been performing exceptionally well this week. +15% ROI 📈. Make sure to check your risk settings for NFP tomorrow.', likes: 67, comments: 23, isLiked: false, createdAt: new Date(Date.now() - 7200000).toISOString(), group: 'robot' },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreatePost = async () => {
    if (!newPostContent.trim()) return;

    try {
      await apiService.post('/community/posts', { content: newPostContent });
      message.success('Post created');
      setNewPostContent('');
      setIsNewPostModalOpen(false);
      fetchPosts();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to create post');
    }
  };

  const handleLike = async (postId: string) => {
    try {
      await apiService.post(`/community/posts/${postId}/like`);
      setPosts(posts.map(p => p.id === postId ? { ...p, isLiked: !p.isLiked, likes: p.isLiked ? p.likes - 1 : p.likes + 1 } : p));
    } catch (error) {
      // Optimistic update for demo
      setPosts(posts.map(p => p.id === postId ? { ...p, isLiked: !p.isLiked, likes: p.isLiked ? p.likes - 1 : p.likes + 1 } : p));
    }
  };

  const handleOpenComments = async (post: Post) => {
    setSelectedPost(post);
    try {
      const response = await apiService.get(`/community/posts/${post.id}/comments`);
      setComments(response.data);
    } catch (error) {
      // Mock comments
      setComments([
        { id: '1', authorName: 'Alex', content: 'Great insight! I was watching that level too.', createdAt: new Date().toISOString() },
        { id: '2', authorName: 'Sarah', content: 'Thanks for sharing 👍', createdAt: new Date().toISOString() },
      ]);
    }
    setIsCommentsModalOpen(true);
  };

  const handleAddComment = async () => {
    if (!newComment.trim() || !selectedPost) return;

    try {
      await apiService.post(`/community/posts/${selectedPost.id}/comments`, { content: newComment });
      setComments([...comments, { id: Date.now().toString(), authorName: user?.firstName || 'You', content: newComment, createdAt: new Date().toISOString() }]);
      setNewComment('');
      message.success('Comment added');
    } catch (error: any) {
      // Demo fallback
      setComments([...comments, { id: Date.now().toString(), authorName: user?.firstName || 'You', content: newComment, createdAt: new Date().toISOString() }]);
      setNewComment('');
    }
  };

  if (!hasCapability('community') && !hasCapability('vip')) {
    return (
      <div className="max-w-2xl mx-auto py-12">
        <LockedCard
          title="Community Access"
          description="Join our exclusive trading community. Connect, share, and learn from profitable traders."
          productSku="signals_monthly"
          features={[
            'Post & Share Ideas',
            'Exclusive Strategy Discussions',
            'Direct Access to Mentors',
            'Daily Market Breakdowns',
          ]}
          price={150}
          billingInterval="monthly"
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              <TeamOutlined className="text-emerald-400" />
            </div>
            Trader Community
          </Title>
          <Text className="text-slate-400">
            Connect, discuss strategies, and grow together
          </Text>
        </div>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          size="large"
          onClick={() => setIsNewPostModalOpen(true)}
          className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg"
        >
          New Post
        </Button>
      </div>

      <div className="glass-card p-1 rounded-2xl border border-slate-700/50">
        <Tabs
          type="card"
          className="custom-tabs !m-0"
          items={[
            { label: <span className="px-2"><GlobalOutlined /> All Posts</span>, key: 'all' },
            { label: <span className="px-2"><FireOutlined /> Trending</span>, key: 'trending' },
            { label: <span className="px-2"><StarOutlined /> Tips & Strategies</span>, key: 'tips' },
          ]}
        />
      </div>

      <div className="space-y-4">
        {posts.map((post) => (
          <div key={post.id} className="glass-card p-6 rounded-2xl hover:border-slate-600 transition-colors duration-200">
            <div className="flex gap-4">
              <Avatar
                icon={<UserOutlined />}
                src={post.authorAvatar}
                size={48}
                className="bg-slate-700 border border-slate-600"
              />
              <div className="flex-1">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-3">
                    <Text className="text-white font-bold text-lg">{post.authorName}</Text>
                    {post.group && (
                      <Tag className="!bg-blue-500/10 !border-blue-500/20 !text-blue-400 font-medium rounded-full px-3">
                        {post.group}
                      </Tag>
                    )}
                  </div>
                  <Text className="text-slate-500 text-sm">
                    {new Date(post.createdAt).toLocaleDateString()}
                  </Text>
                </div>

                <Paragraph className="text-slate-300 !mb-4 text-base leading-relaxed">
                  {post.content}
                </Paragraph>

                <div className="flex items-center gap-6 pt-2 border-t border-slate-700/50">
                  <Tooltip title="Like">
                    <Button
                      type="text"
                      icon={post.isLiked ? <LikeFilled className="text-emerald-400" /> : <LikeOutlined />}
                      onClick={() => handleLike(post.id)}
                      className={`hover:bg-emerald-500/10 !px-2 flex items-center gap-2 ${post.isLiked ? 'text-emerald-400' : 'text-slate-400 hover:text-emerald-400'}`}
                    >
                      <span className="font-medium">{post.likes}</span>
                    </Button>
                  </Tooltip>

                  <Tooltip title="Comment">
                    <Button
                      type="text"
                      icon={<CommentOutlined />}
                      onClick={() => handleOpenComments(post)}
                      className="text-slate-400 hover:text-blue-400 hover:bg-blue-500/10 !px-2 flex items-center gap-2"
                    >
                      <span className="font-medium">{post.comments}</span>
                    </Button>
                  </Tooltip>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* New Post Modal */}
      <Modal
        title={<span className="text-white">Create New Post</span>}
        open={isNewPostModalOpen}
        onCancel={() => setIsNewPostModalOpen(false)}
        footer={null}
        className="glass-modal"
        width={600}
      >
        <div className="space-y-4 pt-4">
          <TextArea
            value={newPostContent}
            onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setNewPostContent(e.target.value)}
            placeholder="Share your trading insights, strategies, or questions..."
            rows={6}
            maxLength={1000}
            className="!bg-slate-900 !border-slate-700 !text-white rounded-xl !resize-none focus:!border-emerald-500 p-4"
          />
          <div className="flex justify-end gap-3">
            <Button onClick={() => setIsNewPostModalOpen(false)} className="!bg-transparent !border-slate-600 !text-slate-300 hover:!text-white">Cancel</Button>
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleCreatePost}
              disabled={!newPostContent.trim()}
              className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg px-6"
            >
              Post
            </Button>
          </div>
        </div>
      </Modal>

      {/* Comments Modal */}
      <Modal
        title={<span className="text-white">Comments</span>}
        open={isCommentsModalOpen}
        onCancel={() => setIsCommentsModalOpen(false)}
        footer={null}
        width={600}
        className="glass-modal"
      >
        {selectedPost && (
          <div className="space-y-4 pt-2">
            <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-700/50 mb-6">
              <div className="flex gap-3">
                <Avatar icon={<UserOutlined />} className="bg-slate-700" />
                <div>
                  <Text className="text-white font-bold block">{selectedPost.authorName}</Text>
                  <Text className="text-slate-300">{selectedPost.content}</Text>
                </div>
              </div>
            </div>

            <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
              <List
                dataSource={comments}
                split={false}
                renderItem={(comment: Comment) => (
                  <List.Item className="!p-0 !border-0 mb-4">
                    <div className="flex gap-3 w-full group">
                      <Avatar icon={<UserOutlined />} size="small" className="bg-slate-700 text-slate-400 mt-1" />
                      <div className="flex-1 bg-slate-800/30 p-3 rounded-tr-xl rounded-br-xl rounded-bl-xl border border-slate-800 group-hover:border-slate-700 transition-colors">
                        <div className="flex justify-between items-start">
                          <Text className="text-emerald-400 font-medium text-sm">{comment.authorName}</Text>
                          <Text className="text-slate-500 text-xs">{new Date(comment.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</Text>
                        </div>
                        <Text className="text-slate-300 block mt-1">{comment.content}</Text>
                      </div>
                    </div>
                  </List.Item>
                )}
                locale={{ emptyText: <div className="text-slate-500 text-center py-4 italic">No comments yet. Be the first to reply!</div> }}
              />
            </div>

            <div className="flex gap-3 mt-4 pt-4 border-t border-slate-800">
              <Input
                value={newComment}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNewComment(e.target.value)}
                placeholder="Write a comment..."
                onPressEnter={handleAddComment}
                className="!bg-slate-900 !border-slate-700 !text-white rounded-xl focus:!border-emerald-500"
              />
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={handleAddComment}
                className="!bg-blue-500 !border-blue-500 !rounded-xl !w-12"
              />
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default CommunityPage;
