// 校园表白墙前端JavaScript

// 全局变量
let currentPage = 1;
let isLoading = false;
let uploadedFiles = [];

// DOM加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 加载表白列表
    loadConfessions();
    
    // 绑定事件
    bindEvents();
});

// 绑定事件函数
function bindEvents() {
    // 表单提交事件
    document.getElementById('confessionForm').addEventListener('submit', handleConfessionSubmit);
    
    // 刷新按钮事件
    document.getElementById('refreshBtn').addEventListener('click', function() {
        currentPage = 1;
        loadConfessions();
    });
    
    // 加载更多按钮事件
    document.getElementById('loadMoreBtn').addEventListener('click', loadMoreConfessions);
    
    // 媒体文件选择事件
    document.getElementById('media').addEventListener('change', handleMediaSelection);
}

// 加载表白列表
function loadConfessions(append = false) {
    if (isLoading) return;
    
    isLoading = true;
    
    // 显示加载状态
    if (!append) {
        document.getElementById('confessionsContainer').innerHTML = `
            <div class="text-center py-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">加载中...</span>
                </div>
                <p class="mt-3">正在加载表白内容...</p>
            </div>
        `;
    }
    
    // 构建API请求URL
    const url = `/api/confessions?page=${currentPage}&per_page=10`;
    
    // 发送请求
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.grouped_confessions && data.grouped_confessions.length > 0) {
                // 渲染表白列表
                renderConfessions(data.grouped_confessions, append);
                
                // 更新加载更多按钮状态
                document.getElementById('loadMoreBtn').style.display = 
                    data.grouped_confessions.length >= 10 ? 'block' : 'none';
                
                currentPage++;
            } else {
                if (!append) {
                    document.getElementById('confessionsContainer').innerHTML = `
                        <div class="text-center py-5">
                            <i class="bi bi-envelope-heart display-1 text-muted"></i>
                            <h4 class="mt-3">还没有表白</h4>
                            <p class="text-muted">成为第一个表白的人吧！</p>
                        </div>
                    `;
                }
                document.getElementById('loadMoreBtn').style.display = 'none';
            }
        })
        .catch(error => {
            console.error('加载表白失败:', error);
            if (!append) {
                document.getElementById('confessionsContainer').innerHTML = `
                    <div class="text-center py-5">
                        <i class="bi bi-exclamation-triangle display-1 text-danger"></i>
                        <h4 class="mt-3">加载失败</h4>
                        <p class="text-muted">无法加载表白内容，请刷新页面重试</p>
                        <button class="btn btn-primary mt-3" onclick="location.reload()">
                            <i class="bi bi-arrow-clockwise"></i> 刷新页面
                        </button>
                    </div>
                `;
            }
            showToast('加载表白失败，请重试', 'error');
        })
        .finally(() => {
            isLoading = false;
        });
}

// 渲染表白列表（按日期分组）
function renderConfessions(groupedConfessions, append = false) {
    const container = document.getElementById('confessionsContainer');
    
    if (!append) {
        container.innerHTML = '';
    }
    
    groupedConfessions.forEach(dayGroup => {
        // 检查是否已存在该日期的分组
        let dateGroupElement = document.getElementById(`date-${dayGroup.date}`);
        
        if (!dateGroupElement) {
            // 创建日期分组
            dateGroupElement = document.createElement('div');
            dateGroupElement.className = 'date-group';
            dateGroupElement.id = `date-${dayGroup.date}`;
            
            dateGroupElement.innerHTML = `
                <div class="date-header">
                    <h3>${dayGroup.display_date}</h3>
                </div>
                <div class="confessions-container" id="confessions-${dayGroup.date}">
                    <!-- 表白卡片将在这里动态添加 -->
                </div>
            `;
            
            container.appendChild(dateGroupElement);
        }
        
        // 获取当天的表白容器
        const dayContainer = document.getElementById(`confessions-${dayGroup.date}`);
        
        // 添加表白卡片
        dayGroup.confessions.forEach(confession => {
            const confessionCard = renderConfessionCard(confession);
            dayContainer.appendChild(confessionCard);
        });
    });
}

// 渲染表白卡片
function renderConfessionCard(confession) {
    // 获取类型标签和图标
    const typeLabels = {
        love: { text: '爱情表白', icon: '💘' },
        friendship: { text: '友情表白', icon: '🤝' },
        admiration: { text: '欣赏表白', icon: '🌟' },
        thanks: { text: '感谢表白', icon: '🙏' }
    };
    
    const type = typeLabels[confession.type] || typeLabels.love;
    
    // 构建媒体内容HTML
    let mediaHTML = '';
    if (confession.media && confession.media.length > 0) {
        mediaHTML = '<div class="media-preview">';
        confession.media.forEach(media => {
            if (media.file_type.startsWith('image/')) {
                mediaHTML += `<img src="/api/media/${media.file_path}" class="media-item" alt="${media.filename}" data-bs-toggle="modal" data-bs-target="#confessionModal" data-id="${confession.id}">`;
            } else if (media.file_type.startsWith('video/')) {
                mediaHTML += `<video src="/api/media/${media.file_path}" class="media-item media-video" controls></video>`;
            }
        });
        mediaHTML += '</div>';
    }
    
    // 创建卡片元素
    const cardElement = document.createElement('div');
    cardElement.className = 'confession-card';
    cardElement.innerHTML = `
        <div class="confession-header">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <h6 class="mb-0">致: <strong>${confession.to}</strong></h6>
                    <h6 class="mb-0">来自: <strong>${confession.from}</strong></h6>
                </div>
                <span class="confession-type type-${confession.type}">${type.icon} ${type.text}</span>
            </div>
        </div>
        <div class="confession-body">
            <p class="confession-content">${confession.content}</p>
            ${mediaHTML}
        </div>
        <div class="confession-footer">
            <span class="confession-timestamp">${confession.timestamp}</span>
            ${confession.view_count ? `<span class="ms-2 text-muted"><i class="bi bi-eye"></i> ${confession.view_count}</span>` : ''}
            <div class="confession-actions">
                <button class="btn btn-like btn-sm" onclick="likeConfession(${confession.id}, this)">
                    <i class="bi bi-heart-fill"></i> ${confession.likes || 0}
                </button>
                <button class="btn btn-outline-primary btn-sm" data-bs-toggle="modal" data-bs-target="#confessionModal" data-id="${confession.id}">
                    <i class="bi bi-eye"></i> 详情
                </button>
            </div>
        </div>
    `;
    
    return cardElement;
}

// 处理表白表单提交
function handleConfessionSubmit(event) {
    event.preventDefault();
    
    // 获取表单数据
    const formData = {
        to: document.getElementById('to').value.trim(),
        from: document.getElementById('from').value.trim(),
        content: document.getElementById('content').value.trim(),
        type: document.getElementById('type').value,
        is_private: false // 所有表白都是公开的
    };
    
    // 提交表白数据
    fetch('/api/confessions', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.id) {
            // 提交成功
            showToast('表白发表成功！', 'success');
            
            // 处理媒体文件上传
            if (uploadedFiles.length > 0) {
                uploadMediaFiles(data.id, uploadedFiles);
            }
            
            // 重置表单
            document.getElementById('confessionForm').reset();
            document.getElementById('mediaPreview').innerHTML = '';
            uploadedFiles = [];
            
            // 刷新表白列表
            currentPage = 1;
            loadConfessions();
        } else {
            showToast('发表失败，请重试', 'error');
        }
    })
    .catch(error => {
        console.error('发表表白失败:', error);
        showToast('发表失败，请重试', 'error');
    });
}

// 加载更多表白
function loadMoreConfessions() {
    loadConfessions(true);
}

// 点赞表白
function likeConfession(confessionId, button) {
    fetch(`/api/confessions/${confessionId}/like`, {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.likes !== undefined) {
            button.innerHTML = `<i class="bi bi-heart-fill"></i> ${data.likes}`;
            button.classList.add('liked');
            button.disabled = true;
        }
    })
    .catch(error => {
        console.error('点赞失败:', error);
        showToast('点赞失败，请重试', 'error');
    });
}

// 媒体文件选择处理
function handleMediaSelection(event) {
    const files = event.target.files;
    const preview = document.getElementById('mediaPreview');
    
    // 清空预览
    preview.innerHTML = '';
    uploadedFiles = [];
    
    if (files.length > 0) {
        Array.from(files).forEach(file => {
            // 检查文件大小（50MB限制）
            if (file.size > 50 * 1024 * 1024) {
                showToast(`文件 "${file.name}" 超过50MB限制`, 'error');
                return;
            }
            
            uploadedFiles.push(file);
            
            // 创建预览元素
            const previewItem = document.createElement('div');
            previewItem.className = 'preview-item';
            
            // 如果是图片，直接显示预览
            if (file.type.startsWith('image/')) {
                const img = document.createElement('img');
                img.src = URL.createObjectURL(file);
                img.className = 'preview-image';
                previewItem.appendChild(img);
            } 
            // 如果是视频，显示视频预览
            else if (file.type.startsWith('video/')) {
                const video = document.createElement('video');
                video.src = URL.createObjectURL(file);
                video.className = 'preview-video';
                video.controls = true;
                previewItem.appendChild(video);
            } 
            // 其他文件类型，显示文件名
            else {
                const fileInfo = document.createElement('div');
                fileInfo.className = 'preview-file';
                fileInfo.innerHTML = `
                    <i class="bi bi-file-earmark"></i>
                    <span>${file.name}</span>
                    <small>(${(file.size / 1024 / 1024).toFixed(2)} MB)</small>
                `;
                previewItem.appendChild(fileInfo);
            }
            
            // 添加删除按钮
            const deleteBtn = document.createElement('button');
            deleteBtn.className = 'btn btn-sm btn-danger preview-delete';
            deleteBtn.innerHTML = '<i class="bi bi-trash"></i>';
            deleteBtn.onclick = function() {
                previewItem.remove();
                const index = uploadedFiles.indexOf(file);
                if (index > -1) {
                    uploadedFiles.splice(index, 1);
                }
                if (uploadedFiles.length === 0) {
                    document.getElementById('media').value = '';
                }
            };
            
            previewItem.appendChild(deleteBtn);
            preview.appendChild(previewItem);
        });
    }
}

// 上传媒体文件
function uploadMediaFiles(confessionId, files) {
    if (files.length === 0) return;
    
    const uploadPromises = files.map(file => {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('confession_id', confessionId);
        
        return fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
    });
    
    Promise.all(uploadPromises)
        .then(responses => Promise.all(responses.map(res => res.json())))
        .then(results => {
            console.log('文件上传成功:', results);
        })
        .catch(error => {
            console.error('文件上传失败:', error);
        });
}

// 渲染表白详情
function renderConfessionDetails(confession) {
    // 获取类型标签和图标
    const typeLabels = {
        love: { text: '爱情表白', icon: '💘' },
        friendship: { text: '友情表白', icon: '🤝' },
        admiration: { text: '欣赏表白', icon: '🌟' },
        thanks: { text: '感谢表白', icon: '🙏' }
    };
    
    const type = typeLabels[confession.type] || typeLabels.love;
    
    // 构建媒体内容HTML
    let mediaHTML = '';
    if (confession.media && confession.media.length > 0) {
        mediaHTML = '<div class="media-preview mt-3">';
        confession.media.forEach(media => {
            if (media.file_type.startsWith('image/')) {
                mediaHTML += `<img src="/api/media/${media.file_path}" class="img-fluid rounded" alt="${media.filename}">`;
            } else if (media.file_type.startsWith('video/')) {
                mediaHTML += `<video src="/api/media/${media.file_path}" class="img-fluid rounded" controls></video>`;
            }
        });
        mediaHTML += '</div>';
    }
    
    // 设置详情内容
    document.getElementById('confessionDetails').innerHTML = `
        <div class="confession-detail">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h5>${type.icon} ${type.text}</h5>
                <span class="badge bg-primary">${confession.timestamp}</span>
            </div>
            <div class="mb-3">
                <span class="badge bg-secondary me-2">致: ${confession.to}</span>
                <span class="badge bg-secondary">来自: ${confession.from}</span>
            </div>
            <div class="card-body p-0 mb-3">
                <p class="card-text">${confession.content}</p>
            </div>
            ${mediaHTML}
            <div class="d-flex justify-content-between mt-3">
                <div>
                    <span class="badge bg-info"><i class="bi bi-heart-fill"></i> ${confession.likes || 0} 赞</span>
                    ${confession.view_count ? `<span class="badge bg-info ms-2"><i class="bi bi-eye"></i> ${confession.view_count} 次查看</span>` : ''}
                </div>
            </div>
        </div>
    `;
}

// 表白详情模态框事件
document.addEventListener('show.bs.modal', function(event) {
    const button = event.relatedTarget;
    const confessionId = button.getAttribute('data-id');
    
    if (confessionId) {
        fetch(`/api/confessions/${confessionId}`)
        .then(response => response.json())
        .then(data => {
            renderConfessionDetails(data);
        })
        .catch(error => {
            console.error('加载表白详情失败:', error);
            document.getElementById('confessionDetails').innerHTML = '<p class="text-center text-danger">加载失败，请重试</p>';
        });
    }
});

// 显示Toast通知
function showToast(message, type = 'info') {
    const toastElement = document.getElementById('toast');
    const toastBody = toastElement.querySelector('.toast-body');
    const toastHeader = toastElement.querySelector('.toast-header i');
    
    // 设置消息和样式
    toastBody.textContent = message;
    
    // 设置图标和颜色
    toastHeader.className = 'bi me-2';
    switch (type) {
        case 'success':
            toastHeader.classList.add('bi-check-circle-fill', 'text-success');
            break;
        case 'error':
            toastHeader.classList.add('bi-exclamation-triangle-fill', 'text-danger');
            break;
        case 'warning':
            toastHeader.classList.add('bi-exclamation-triangle-fill', 'text-warning');
            break;
        default:
            toastHeader.classList.add('bi-info-circle-fill', 'text-primary');
    }
    
    // 显示Toast
    const toast = new bootstrap.Toast(toastElement);
    toast.show();
}