#!/bin/bash

# 部署脚本 - 校园表白墙系统

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 打印函数
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查Git是否已安装
check_git() {
    if ! command -v git &> /dev/null; then
        print_error "Git未安装，请先安装Git"
        exit 1
    fi
    print_info "Git已安装"
}

# 初始化Git仓库
init_git() {
    if [ ! -d ".git" ]; then
        print_info "初始化Git仓库..."
        git init
        print_info "Git仓库初始化完成"
    else
        print_warning "Git仓库已存在"
    fi
}

# 添加文件到暂存区
add_files() {
    print_info "添加文件到暂存区..."
    git add .
    print_info "文件已添加到暂存区"
}

# 提交更改
commit_changes() {
    print_info "提交更改..."
    git commit -m "Update confession wall project"
    print_info "更改已提交"
}

# 添加远程仓库
add_remote() {
    if [ -z "$1" ]; then
        print_error "请提供GitHub仓库URL"
        print_info "用法: ./deploy.sh add-remote https://github.com/username/confession-wall.git"
        exit 1
    fi
    
    # 检查是否已存在远程仓库
    if git remote get-url origin &> /dev/null; then
        print_warning "远程仓库已存在，更新远程URL..."
        git remote set-url origin $1
    else
        print_info "添加远程仓库..."
        git remote add origin $1
    fi
    
    print_info "远程仓库已添加/更新: $1"
}

# 推送到GitHub
push_to_github() {
    print_info "推送到GitHub..."
    
    # 检查主分支名称
    MAIN_BRANCH=$(git branch --show-current)
    if [ -z "$MAIN_BRANCH" ]; then
        MAIN_BRANCH="main"
    fi
    
    # 设置上游分支
    git push -u origin $MAIN_BRANCH
    print_info "代码已推送到GitHub"
}

# 创建GitHub仓库
create_github_repo() {
    if [ -z "$1" ]; then
        print_error "请提供仓库名称"
        print_info "用法: ./deploy.sh create-repo confession-wall"
        exit 1
    fi
    
    REPO_NAME=$1
    GITHUB_TOKEN=$2
    
    if [ -z "$GITHUB_TOKEN" ]; then
        print_error "请提供GitHub Token"
        print_info "用法: ./deploy.sh create-repo confession-wall your_github_token"
        exit 1
    fi
    
    print_info "创建GitHub仓库: $REPO_NAME"
    
    # 使用GitHub API创建仓库
    curl -X POST \
        -H "Authorization: token $GITHUB_TOKEN" \
        -H "Accept: application/vnd.github.v3+json" \
        https://api.github.com/user/repos \
        -d "{\"name\":\"$REPO_NAME\",\"description\":\"校园表白墙系统\",\"private\":false}"
    
    REPO_URL="https://github.com/$(git config user.name)/$REPO_NAME.git"
    add_remote $REPO_URL
    push_to_github
}

# 完整部署流程
deploy_to_github() {
    if [ -z "$1" ]; then
        print_error "请提供GitHub仓库URL"
        print_info "用法: ./deploy.sh deploy https://github.com/username/confession-wall.git"
        exit 1
    fi
    
    print_info "开始部署到GitHub..."
    
    check_git
    init_git
    add_files
    commit_changes
    add_remote $1
    push_to_github
    
    print_info "部署完成！"
    print_info "仓库地址: $1"
}

# 显示帮助信息
show_help() {
    echo "校园表白墙系统部署脚本"
    echo ""
    echo "用法:"
    echo "  ./deploy.sh <command> [arguments]"
    echo ""
    echo "命令:"
    echo "  init                    初始化Git仓库"
    echo "  add-remote <url>        添加或更新远程仓库"
    echo "  push                    推送到远程仓库"
    echo "  deploy <url>            完整部署到GitHub仓库"
    echo "  create-repo <name>      创建GitHub仓库并部署"
    echo "  help                    显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  ./deploy.sh init"
    echo "  ./deploy.sh deploy https://github.com/username/confession-wall.git"
    echo "  ./deploy.sh create-repo confession-wall your_github_token"
}

# 主函数
main() {
    case "$1" in
        "init")
            check_git
            init_git
            add_files
            commit_changes
            ;;
        "add-remote")
            add_remote $2
            ;;
        "push")
            push_to_github
            ;;
        "deploy")
            deploy_to_github $2
            ;;
        "create-repo")
            create_github_repo $2 $3
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

# 执行主函数
main $@